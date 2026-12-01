"""Host-local repository protection; legacy rules are read as data, never run."""
import ast
import json
import os
from pathlib import Path
import re
import stat

NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._+-]{0,127}\Z')


def read(path, owner=None):
    path = Path(path)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    owner = os.geteuid() if owner is None else owner
    if (not stat.S_ISREG(info.st_mode) or info.st_uid not in (0, owner)
            or info.st_mode & 0o022 or info.st_size > 1024 * 1024):
        raise ValueError('Repository policy input must be a protected regular file')
    return path.read_text()


def names(value):
    if (not isinstance(value, list) or len(value) > 10000
            or any(not isinstance(name, str) or not NAME.fullmatch(name) for name in value)):
        raise ValueError('Invalid protected repository names')
    return set(value)


def protected(path, owner=None):
    text = read(path, owner)
    if text is None:
        return set()
    try:
        value = json.loads(text)
    except ValueError as error:
        raise ValueError('Invalid repository protection policy') from error
    if not isinstance(value, dict) or set(value) != {'protected'}:
        raise ValueError('Invalid repository protection policy')
    return names(value['protected'])


def legacy_protected(path, owner=None):
    text = read(path, owner)
    if text is None:
        return set()
    tree = ast.parse(text)
    result = set()
    for function in tree.body:
        if not isinstance(function, ast.FunctionDef) or function.name != 'repo_path' or not function.args.args:
            continue
        parameter = function.args.args[0].arg

        def positive_terms(test):
            if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or):
                for term in test.values:
                    yield from positive_terms(term)
            elif (isinstance(test, ast.Compare) and len(test.ops) == 1
                  and isinstance(test.ops[0], ast.In) and isinstance(test.left, ast.Name)
                  and test.left.id == parameter and isinstance(test.comparators[0], (ast.Set, ast.List, ast.Tuple))):
                yield test.comparators[0]

        for statement in function.body:
            if not isinstance(statement, ast.If) or len(statement.body) != 1 or not isinstance(statement.body[0], ast.Raise):
                continue
            for expression in positive_terms(statement.test):
                result.update(names(list(ast.literal_eval(expression))))
    return result


def initial(path, legacy, owner=None):
    """Preserve an existing operator policy verbatim; otherwise import old guards."""
    if read(path, owner) is not None:
        protected(path, owner)
        return None
    return (json.dumps({'protected': sorted(legacy_protected(legacy, owner))}, indent=2) + '\n').encode()


def preserve(path, legacy, owner=None):
    """Capture guards before an RPM replaces the helper that contains them."""
    data = initial(path, legacy, owner)
    if data is None:
        return
    path = Path(path)
    owner = os.geteuid() if owner is None else owner
    # Validate existing ancestors before creating anything below them.
    for parent in (path.parent, *path.parent.parents):
        try:
            info = parent.lstat()
        except FileNotFoundError:
            continue
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid not in (0, owner)
                or (info.st_mode & 0o022 and not (info.st_uid == 0 and info.st_mode & stat.S_ISVTX))):
            raise ValueError('Repository policy needs protected parent directories')
    path.parent.mkdir(mode=0o750, parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        protected(path, owner)
        return
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink()
        raise
