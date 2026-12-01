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
import mykos_repository_policy as policy
import mykos_admin as admin
import mykos_instance_transfer as transfer
import mykos_containers as containers
import mykos_runtime as runtime
import mykos_snapshots as snapshots

ROOT=Path(__file__).resolve().parents[1]
CODE='01234567'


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
