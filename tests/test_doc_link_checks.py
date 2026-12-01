"""Catch published documentation failures that relative-only checks missed."""
from pathlib import Path
import shutil,subprocess,sys
import pytest
ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('kind',['absolute-page','absolute-anchor','repository-config','source-readme-anchor'])
def test_checker_rejects_broken_owned_links(tmp_path,kind):
    tree=tmp_path/'source'
    for name in ('docs','tools/docs','services/web'):
        shutil.copytree(ROOT/name,tree/name)
    (tree/'repo').mkdir()
    for name in ('mykos-el9.repo','mykos-el10.repo'):shutil.copy2(ROOT/'repo'/name,tree/'repo'/name)
    page=tree/'docs/rendered/README.html'
    if kind=='source-readme-anchor':
        (tree/'README.md').write_text('[Broken source link](https://myk.sh/mykos/docs/RPM.html#no-such-section)')
    elif kind=='repository-config':(tree/'repo/mykos-el9.repo').unlink()
    else:
        href='/mykos/docs/no-such-guide.html' if kind=='absolute-page' else 'https://myk.sh/mykos/docs/RPM.html#no-such-section'
        page.write_text(page.read_text()+'<a href="'+href+'">Broken fixture</a>')
    result=subprocess.run([sys.executable,'-B',str(tree/'tools/docs/check.py')],capture_output=True,text=True)
    assert result.returncode!=0,'The checker accepted a broken published documentation link'
    assert 'missing page or asset' in result.stderr or 'missing anchor' in result.stderr,result.stderr
