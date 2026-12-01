# Appended to the policy module at RPM build time; no installed import is needed.
def rpm_pre(root=None):
    import sqlite3
    import subprocess
    import time
    root = Path('/') if root is None else Path(root)
    jobs = root/'opt/mykos-web/data/pxe/jobs.db'
    if jobs.exists():
        with sqlite3.connect(jobs.resolve().as_uri()+'?mode=ro', uri=True) as connection:
            active = connection.execute("SELECT 1 FROM jobs WHERE expires>? AND state IN ('armed','booting','applying','firstboot') LIMIT 1", (int(time.time()),)).fetchone()
            if active:
                raise SystemExit('Finish or revoke active PXE staging jobs before upgrading MYKOS')
    preserve(root/'etc/mykos/repository-policy.json', root/'usr/local/sbin/mykos_admin.py')
    if root == Path('/'):
        if subprocess.run(['/usr/bin/getent','group','mykosweb'], stdout=subprocess.DEVNULL).returncode:
            subprocess.run(['/usr/sbin/groupadd','--system','mykosweb'], check=True)
        if subprocess.run(['/usr/bin/getent','passwd','mykosweb'], stdout=subprocess.DEVNULL).returncode:
            subprocess.run(['/usr/sbin/useradd','--system','--gid','mykosweb','--home-dir','/opt/mykos-web','--shell','/sbin/nologin','mykosweb'], check=True)


if __name__ == '__main__':
    rpm_pre()
