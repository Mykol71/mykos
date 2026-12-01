"""Stored identities and generic repositories survive source-only renaming."""
from pathlib import Path
from contextlib import nullcontext
import importlib.util
import importlib.machinery
import json
import os
import sqlite3
import sys
import time
import types

import pytest
import mykos_backup_restore as backup
import mykos_repository_policy as policy
import mykos_admin as admin
import mykos_instance_transfer as transfer
import mykos_containers as containers
import mykos_runtime as runtime
import mykos_snapshots as snapshots

ROOT=Path(__file__).resolve().parents[1]
CODE='01234567'


@pytest.fixture
def account(tmp_path):
    path=tmp_path/'backups'/('archive-'+CODE)
    (path/'etc').mkdir(parents=True);(path/'home').mkdir()
    return path,{'backup_root':str(path.parent)}


def test_existing_backup_discovered_without_renaming(account):
    path,settings=account
    assert backup.directory(CODE,settings)==path
    assert backup.available(CODE,settings)
    assert backup.directory('87654321',settings) is None
    assert backup.mount_pairs(CODE,settings)==[(path/'etc','/etc'),(path/'home','/home')]


def test_duplicate_backup_accounts_require_explicit_selection(account):
    path,settings=account
    (path.parent/('backup-'+CODE)).mkdir()
    with pytest.raises(ValueError,match='Multiple'):backup.directory(CODE,settings)
    settings['backup_accounts']={CODE:path.name}
    assert backup.directory(CODE,settings)==path
    settings['backup_accounts'][CODE]='missing-'+CODE
    assert backup.directory(CODE,settings) is None


@pytest.mark.parametrize('name',['../archive-01234567','archive-87654321','/archive-01234567','--01234567',None])
def test_explicit_backup_selection_rejects_unsafe_or_wrong_id(account,name):
    _,settings=account;settings['backup_accounts']={CODE:name}
    with pytest.raises(ValueError):backup.directory(CODE,settings)


def test_backup_identity_and_source_are_preserved(account,tmp_path,monkeypatch):
    path,settings=account;guest=tmp_path/'guest';(guest/'etc').mkdir(parents=True)
    user=path.name
    passwd=f'root:x:0:0:root:/root:/bin/bash\nalice:x:1001:1001:User:/home/alice:/bin/bash\n{user}:x:1004:1004:Backup:/home/{user}:/bin/bash\n'
    group=f'root:x:0:\nalice:x:1001:\n{user}:x:1004:\n'
    for root in (path,guest):
        for name,value in {'passwd':passwd,'group':group,'shadow':f'alice:*:::::::\n{user}:*:::::::\n','gshadow':f'alice:*::\n{user}:*::\n'}.items():(root/'etc'/name).write_text(value)
    (guest/'home'/user).mkdir(parents=True);(guest/'home'/user/'obsolete').write_text('guest only')
    before={str(p.relative_to(path)):p.read_bytes() for p in path.rglob('*') if p.is_file()}
    def apply(root,plan):
        for name,text in plan['files'].items():(root/'etc'/name).write_text(text)
        return plan['summary']
    monkeypatch.setattr(backup.identity,'apply',apply)
    monkeypatch.setattr(backup.os,'chown',lambda *a:None)
    backup.prepare(CODE,settings,guest,CODE+'.example')
    assert user not in (guest/'etc/passwd').read_text()
    assert 'alice:x:1001:' in (guest/'etc/passwd').read_text()
    assert not (guest/'home'/user).exists()
    assert before=={str(p.relative_to(path)):p.read_bytes() for p in path.rglob('*') if p.is_file()}


def test_existing_backup_mount_used_by_copy_and_restore(account,tmp_path,monkeypatch):
    path,settings=account
    monkeypatch.setattr(runtime,'config',lambda:settings)
    monkeypatch.setattr(transfer.vm,'POS',tmp_path/'pos')
    monkeypatch.setattr(containers,'unshared',lambda *a:None)
    monkeypatch.setattr(containers,'all_containers',lambda:[])
    state={'Id':'fixture','Config':{'Labels':{}},'Mounts':[{'Type':'bind','Source':str(path/'home'),'Destination':'/home','RW':True}]}
    assert transfer.native_mounts(CODE,state)==[{'source':str(path/'home'),'destination':'/home','rw':True}]
    assert snapshots.native_restore_allowed(CODE,path/'home',state)
    assert not snapshots.native_restore_allowed('87654321',path/'home',state)
    assert not snapshots.native_restore_allowed(CODE,tmp_path,state)
    outside=tmp_path/'outside';outside.mkdir();(path/'escape').symlink_to(outside)
    assert not backup.managed_path(CODE,path/'escape',settings)
    assert not snapshots.native_restore_allowed(CODE,path/'escape',state)


def test_backup_account_symlink_is_never_discovered(tmp_path):
    root=tmp_path/'backups';root.mkdir();outside=tmp_path/'other';outside.mkdir()
    (root/('archive-'+CODE)).symlink_to(outside)
    with pytest.raises(ValueError,match='symlink'):backup.directory(CODE,{'backup_root':str(root)})


def test_private_and_volume_restore_do_not_require_backup_configuration(tmp_path,monkeypatch):
    monkeypatch.setattr(snapshots.vm,'POS',tmp_path/'pos')
    monkeypatch.setattr(runtime,'config',lambda:pytest.fail('Unrelated backup configuration read'))
    assert snapshots.native_restore_allowed(CODE,tmp_path/'pos'/('.'+CODE)/'data',{})
    volume=tmp_path/'volume'
    assert snapshots.native_restore_allowed(CODE,volume,{'Mounts':[{'Type':'volume','Source':str(volume)}]})


def repo(root,name):
    path=root/name;(path/'repodata').mkdir(parents=True);(path/'repodata/repomd.xml').write_text('<repomd/>');return path


def test_custom_repo_lists_and_deletes_but_local_protection_survives(tmp_path,monkeypatch):
    repos=tmp_path/'repos';custom=repo(repos,'epel-9');private=repo(repos,'private-vault')
    cfg=tmp_path/'policy.json';cfg.write_text('{"protected":["private-vault"]}');cfg.chmod(0o600)
    monkeypatch.setattr(admin,'REPOS',repos);monkeypatch.setattr(admin,'REPOSITORY_POLICY',cfg)
    monkeypatch.setattr(admin,'REPOSITORY_SOURCE',tmp_path/'no-source.json')
    monkeypatch.setattr(admin,'REPOSITORY_DOWNLOADS',tmp_path/'no-downloads.json')
    monkeypatch.setattr(admin,'LOCK',tmp_path/'admin.lock');monkeypatch.setattr(admin,'REPO_SYNC_LOCK',tmp_path/'sync.lock')
    monkeypatch.setattr(admin,'sizes',lambda *a:{});monkeypatch.setattr(admin,'service_state',lambda *a:'inactive')
    monkeypatch.setattr(admin,'latest_rpm',lambda *a:None)
    assert [r['name'] for r in admin.repo_status()['repos']]==['epel-9']
    with pytest.raises(ValueError,match='managed'):admin.dispatch(['repo-action','delete','private-vault','{}'])
    assert private.exists()
    assert admin.dispatch(['repo-action','delete','epel-9','{}'])['ok']
    assert not custom.exists() and private.exists()


@pytest.mark.parametrize('bad',['{','[]','{"protected":"private-vault"}','{"protected":["../outside"]}'])
def test_invalid_repository_policy_fails_closed(tmp_path,bad):
    cfg=tmp_path/'policy.json';cfg.write_text(bad);cfg.chmod(0o600)
    with pytest.raises(ValueError):policy.protected(cfg)


def test_policy_rejects_writable_and_symlink_files(tmp_path):
    cfg=tmp_path/'policy.json';cfg.write_text('{"protected":[]}');cfg.chmod(0o666)
    with pytest.raises(ValueError,match='protected'):policy.protected(cfg)
    cfg.chmod(0o600);link=tmp_path/'link';link.symlink_to(cfg)
    with pytest.raises(ValueError,match='protected'):policy.protected(link)


def legacy(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("raise RuntimeError('never execute this old module')\ndef repo_path(name):\n    if name in {'private-vault','support'} or name.startswith('RPM-GPG'):\n        raise ValueError('Not managed')\n    if name not in {'epel-9'}:\n        raise ValueError('not allowed')\n    return name\n")
    path.chmod(0o644)


def test_legacy_policy_is_parsed_not_executed_and_existing_edits_win(tmp_path):
    old=tmp_path/'old.py';legacy(old);cfg=tmp_path/'config/policy.json'
    policy.preserve(cfg,old)
    assert policy.protected(cfg)=={'private-vault','support'}
    assert cfg.stat().st_mode & 0o777==0o600
    edited=b'{"protected": ["operator-choice"]}\n';cfg.write_bytes(edited)
    policy.preserve(cfg,old)
    assert cfg.read_bytes()==edited


def rpm_program():
    namespace={'__name__':'rpm_pre_test'}
    text=(ROOT/'services/helpers/mykos_repository_policy.py').read_text()+'\n'+(ROOT/'packaging/rpm/pre_install.py').read_text()
    exec(compile(text,'generated-rpm-pre.py','exec'),namespace)
    return namespace['rpm_pre']


def test_rpm_pre_preserves_guards_before_helper_is_replaced(tmp_path):
    old=tmp_path/'usr/local/sbin/mykos_admin.py';legacy(old)
    rpm_program()(tmp_path)
    cfg=tmp_path/'etc/mykos/repository-policy.json'
    old.write_text('# payload now replaced the old implementation\n')
    assert policy.protected(cfg)=={'private-vault','support'}
    assert '%pre -p %{mykos_python} -f %{_builddir}/%{buildsubdir}/mykos-rpm-pre.py' in (ROOT/'packaging/rpm/mykos.spec').read_text()


def test_rpm_pre_active_job_stops_before_any_policy_write(tmp_path):
    jobs=tmp_path/'opt/mykos-web/data/pxe/jobs.db';jobs.parent.mkdir(parents=True)
    with sqlite3.connect(jobs) as c:
        c.execute('CREATE TABLE jobs (expires REAL,state TEXT)')
        c.execute('INSERT INTO jobs VALUES (?,?)',(time.time()+1000,'booting'))
    with pytest.raises(SystemExit,match='Finish'):rpm_program()(tmp_path)
    assert not (tmp_path/'etc').exists()


def test_installer_imports_legacy_guards_and_preserves_operator_policy(tmp_path):
    from test_installer import run
    root=tmp_path/'root';old=root/'usr/local/sbin/mykos_admin.py';legacy(old)
    run(root,'install')
    cfg=root/'etc/mykos/repository-policy.json'
    assert policy.protected(cfg)=={'private-vault','support'}
    cfg.write_text('{"protected":["operator-choice"]}\n');before=cfg.read_bytes()
    run(root,'install');run(root,'verify')
    assert cfg.read_bytes()==before
