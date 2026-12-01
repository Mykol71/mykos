"""Resolve documentation links against shipped pages and canonical repository data."""
from pathlib import Path
from urllib.parse import unquote,urlsplit
OWNED_HOSTS={'myk.sh','mykol.com','repo.myk.sh'}
APP_ROUTES={'/mykos','/mykos/','/mykos/api/v2/docs','/mykos/api/v2/openapi.json',
            '/mykos/api/web/mykos/rpm-downloads','/mykos/api/web/mykos/rpm-downloads/view'}

def resolve(href,current,root):
    """Return (file, fragment), or None for external/dynamic routes."""
    root=Path(root);url=urlsplit(href);path=unquote(url.path)
    if url.scheme and url.scheme not in ('http','https'):return None
    if url.netloc:
        if url.hostname not in OWNED_HOSTS:return None
        if path.startswith('/repos/mykos-1.5-for-x86_64-el') or path.startswith('/mykos-1.5-for-x86_64-el'):
            name=path.rsplit('/',1)[-1]
            if name in ('mykos-el9.repo','mykos-el10.repo'):return root/'repo'/name,''
            return None
        if not path.startswith('/mykos'):return None
    if path in APP_ROUTES:return None
    if path in ('/mykos/docs','/mykos/docs/'):return root/'docs/rendered/README.html',url.fragment
    if path.startswith('/mykos/docs/'):
        relative=path[len('/mykos/docs/'):]
        if '..' in Path(relative).parts:raise ValueError('Documentation path escapes its root: '+href)
        if relative.endswith(('.md','.html')) and '/' not in relative:
            return root/'docs/rendered'/(relative.rsplit('.',1)[0]+'.html'),url.fragment
        return root/'docs'/relative,url.fragment
    if path.startswith('/'):raise ValueError('Unclassified application link: '+href)
    file=Path(current) if not path else Path(current).parent/path
    return file.resolve(),url.fragment
