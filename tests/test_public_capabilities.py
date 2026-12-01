"""The public distribution stages images without account-backup capabilities."""
from pathlib import Path
import subprocess,sys
import pytest
from fastapi.testclient import TestClient
from test_api_identity import environment,login,app,mykos_api_keys
import mykos_snapshots as snapshots
import mykos_instance_transfer as transfer
import mykos_containers as containers

@pytest.mark.parametrize('endpoint',['/api/web/stage','/api/v2/actions/stage'])
def test_removed_stage_option_is_rejected(environment,endpoint):
    browser=login('operator','operator-password-123')
    key=mykos_api_keys.create('public-admin','admin')
    response=browser.post(endpoint,headers={'Origin':'https://testserver','X-MYKOS-API-Key':key},json={'shop':'01234567','os':'rh9','restore':True})
    assert response.status_code==422
    assert environment[1]==[]
    browser.close()


def test_external_mount_is_not_admitted_as_managed_data(tmp_path,monkeypatch):
    external=tmp_path/'external';external.mkdir()
    monkeypatch.setattr(transfer.vm,'POS',tmp_path/'pos')
    monkeypatch.setattr(containers,'unshared',lambda *a:None)
    monkeypatch.setattr(containers,'all_containers',lambda:[])
    state={'Id':'fixture','Mounts':[{'Type':'bind','Source':str(external),'Destination':'/home','RW':True}]}
    with pytest.raises(ValueError,match='unmanaged'):transfer.native_mounts('01234567',state)
    assert not snapshots.native_restore_allowed('01234567',external,state)
    assert snapshots.native_restore_allowed('01234567',tmp_path/'pos/.01234567/data',{})
    assert snapshots.native_restore_allowed('01234567',external,{'Mounts':[{'Type':'volume','Source':str(external)}]})


def test_upgrade_removes_retired_code_and_preserves_external_data(tmp_path):
    source=Path(__file__).resolve().parents[1]
    previous=source.parents[1]/'mykos-instance-id306/source'
    if not previous.exists():pytest.skip('Previous frozen release is only available in the release workspace')
    root=tmp_path/'root';storage=root/'backups';storage.mkdir(parents=True);sentinel=storage/'data';sentinel.write_text('preserve')
    def run(tree,action):
        p=subprocess.run([sys.executable,'-B',str(tree/'bin/mykos-install'),action,'--root',str(root)],capture_output=True,text=True)
        assert p.returncode==0,p.stdout+p.stderr
    run(previous,'install');assert (root/'usr/local/sbin/mykos_backup_restore.py').exists()
    run(source,'install');run(source,'verify')
    assert not (root/'usr/local/sbin/mykos_backup_restore.py').exists()
    assert not (root/'usr/local/sbin/mykos_backup_identity.py').exists()
    assert not (root/'usr/local/share/mykos/back/MENU').exists()
    assert sentinel.read_text()=='preserve'
