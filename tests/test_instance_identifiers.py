"""External identifier contracts: API responses, operator hooks and CLI selection."""
from pathlib import Path
import os
import subprocess
import pytest
from fastapi.testclient import TestClient
from test_api_identity import environment,app,mykos_api_keys
import mykos_image_build as image_build

@pytest.mark.parametrize('suffix',['','/status','/network','/resources','/vpn','/details'])
def test_api_responses_keep_eight_digit_instance_id(environment,suffix):
    key=mykos_api_keys.create('identifier-contract','read')
    client=TestClient(app.app,base_url='https://testserver')
    response=client.get('/api/v2/nodes/01234567'+suffix,headers={'X-MYKOS-API-Key':key})
    assert response.status_code==200,response.text
    assert response.json()['instance_id']=='01234567'
    client.close()


def test_operator_hook_receives_instance_identifier(tmp_path,monkeypatch):
    hook_dir=tmp_path/'hooks';hook_dir.mkdir();hook=hook_dir/'rh9'
    hook.write_text('#!/bin/sh\nexit 0\n');hook.chmod(0o700)
    original_lstat=Path.lstat
    def owned_lstat(path):
        info=original_lstat(path)
        if path==hook:
            fields=list(info);fields[4]=0;return os.stat_result(fields)
        return info
    monkeypatch.setattr(Path,'lstat',owned_lstat)
    monkeypatch.setattr(image_build,'Path',lambda value:hook_dir if value=='/etc/mykos/instance-hooks' else Path(value))
    calls=[];monkeypatch.setattr(image_build.subprocess,'run',lambda *args,**kwargs:calls.append((args,kwargs)))
    image_build.instance_setup('01234567',{'os':'rh9','name':'01234567.example'})
    args,options=calls[0]
    assert args[0]==[str(hook),'01234567','01234567.example']
    assert options['env']['MYKOS_INSTANCE_ID']=='01234567'
    assert options['env']['MYKOS_CONTAINER_NAME']=='01234567.example'


def test_cli_selection_preserves_existing_numbered_instance_files(tmp_path):
    source=(Path(__file__).resolve().parents[1]/'pos/pos').read_text()
    function=source[source.index('set_working_instance_id() {'):source.index('\ninstall() {')]
    for suffix,value in [('container','01234567.example'),('imagetype','rh9'),('postype','rh9')]:
        (tmp_path/('.01234567.'+suffix)).write_text(value)
    result=subprocess.run(['bash','-c',function+'\nset_working_instance_id\nprintf "\\n%s %s\\n" "$INSTANCE_ID" "$CONTAINER"\n'],cwd=tmp_path,input='01234567\n',capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert (tmp_path/'.instance_id').read_text()=='01234567\n'
    assert '01234567 01234567.example' in result.stdout
    assert (tmp_path/'.01234567.container').read_text()=='01234567.example'
