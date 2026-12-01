"""Public installer payload and monitoring output remain generic."""
from pathlib import Path
from types import SimpleNamespace
import importlib.machinery
import importlib.util
ROOT=Path(__file__).resolve().parents[1]


def test_installer_omits_optional_provisioning(tmp_path):
    loader=importlib.machinery.SourceFileLoader('edition_installer',str(ROOT/'bin/mykos-install'))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    mod=importlib.util.module_from_spec(spec);loader.exec_module(mod)
    entries=mod.Installer(SimpleNamespace(root=str(tmp_path),python='/usr/bin/python3.11',public_origin='https://example.test')).entries(include_extensions=False)
    for name in ('pxe_api.py','pxe-ui.js','mykos_business_desktops.py','mykos-pxe'):
        assert not any(Path(n).name==name for n in entries)


def test_only_core_monitoring_fields_leave_collectors():
    spec=importlib.util.spec_from_file_location('edition_monitoring',ROOT/'services/web/generic_monitoring.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    extra={'private_app':{'version':'private'},'PRIVATE_APP_status':True,'unknown_extension':True,17:'private'}
    assert mod.details({'details':{'1':{**extra,'running':True,'image':'example'}}})=={'details':{'1':{'running':True,'image':'example'}}}
    assert mod.extended({'nodes':{'1':{**extra,'resources':{'cpu':'1%'}}}})=={'nodes':{'1':{'resources':{'cpu':'1%'}}}}
    assert mod.details({'details':{'1':{'resources':{'cpu':'1%'},'os_version':'9'}}})['details']['1']=={'os_version':'9'}
    assert mod.extended({'nodes':{'1':{'image':'private','ipv4':'192.0.2.1'}}})['nodes']['1']=={'ipv4':'192.0.2.1'}
