"""Local demonstration storage. Never store message text or identifier values."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
from contextlib import contextmanager

DATA_DIR = Path(os.getenv('CHILDSAFE_DATA_DIR', str(Path(__file__).resolve().parents[2]/'var')))
LOGIN_SECONDS = 8 * 3600
CONVERSATION_SECONDS = 30 * 60


@contextmanager
def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA_DIR/'school.db', timeout=15)
    try:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        with db:
            yield db
    finally:
        db.close()


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600_000).hex()


def initialize():
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS teacher_lessons(
          id TEXT PRIMARY KEY, topic TEXT NOT NULL, aliases TEXT NOT NULL, explanation TEXT NOT NULL,
          hint TEXT NOT NULL, revision INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS policies(id TEXT PRIMARY KEY, name TEXT NOT NULL, age INTEGER NOT NULL,
          mode TEXT NOT NULL, version INTEGER NOT NULL, updated REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, role TEXT NOT NULL, salt TEXT NOT NULL,
          password_hash TEXT NOT NULL, policy_id TEXT REFERENCES policies(id));
        CREATE TABLE IF NOT EXISTS logins(token_hash TEXT PRIMARY KEY, username TEXT REFERENCES users(username), expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(username TEXT PRIMARY KEY, failures INTEGER NOT NULL, until REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, username TEXT REFERENCES users(username),
          policy_version INTEGER NOT NULL, categories TEXT NOT NULL, turn INTEGER NOT NULL, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, username TEXT NOT NULL, created REAL NOT NULL,
          decision TEXT NOT NULL, reasons TEXT NOT NULL, categories TEXT NOT NULL, policy_version INTEGER NOT NULL,
          redactions INTEGER NOT NULL, elapsed_ms REAL NOT NULL);
        ''')
        if db.execute('SELECT COUNT(*) FROM users').fetchone()[0]:
            return
        now=time.time()
        db.executemany('INSERT INTO policies VALUES(?,?,?,?,?,?)',[
            ('junior','Junior learning',10,'learn',1,now),('senior','Senior practice',16,'practice',1,now)])
        credentials=[]
        for username,role,policy in [('teacher','teacher',None),('student1','student','junior'),('student2','student','senior')]:
            password=secrets.token_urlsafe(12)
            salt=secrets.token_hex(16)
            db.execute('INSERT INTO users VALUES(?,?,?,?,?)',(username,role,salt,password_hash(password,salt),policy))
            credentials.append(f'{username}: {password}')
        # Local operator-only demo handout, never served or included in ZIP exports.
        (DATA_DIR/'DEMO_LOGINS.txt').write_text('ChildSafe-X local demonstration accounts\nKeep this file on your laptop. Do not publish it.\n\n'+'\n'.join(credentials)+'\n',encoding='utf-8')


def login(username,password):
    now=time.time()
    with connect() as db:
        attempt=db.execute('SELECT * FROM attempts WHERE username=?',(username,)).fetchone()
        if attempt and attempt['until']>now and attempt['failures']>=5:
            return None,'locked'
        row=db.execute('SELECT * FROM users WHERE username=?',(username,)).fetchone()
        salt=row['salt'] if row else '0'*32
        candidate=password_hash(password,salt)
        if not row or not hmac.compare_digest(candidate,row['password_hash']):
            count=(attempt['failures'] if attempt and attempt['until']>now else 0)+1
            db.execute('INSERT OR REPLACE INTO attempts VALUES(?,?,?)',(username,count,now+300))
            return None,'invalid'
        db.execute('DELETE FROM attempts WHERE username=?',(username,))
        db.execute('DELETE FROM logins WHERE expires<=?',(now,))
        token=secrets.token_urlsafe(32)
        db.execute('INSERT INTO logins VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),username,now+LOGIN_SECONDS))
        return token,None


def user_for_token(token):
    with connect() as db:
        row=db.execute('''SELECT u.username,u.role,u.policy_id FROM logins l JOIN users u ON u.username=l.username
            WHERE l.token_hash=? AND l.expires>?''',(hashlib.sha256(token.encode()).hexdigest(),time.time())).fetchone()
        return dict(row) if row else None


def logout(token):
    with connect() as db:
        db.execute('DELETE FROM logins WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),))


class LessonConflict(ValueError):
    """A lesson edit would overwrite an existing topic or a newer revision."""


def _lesson_rows(db):
    lessons = []
    for row in db.execute('SELECT * FROM teacher_lessons ORDER BY topic COLLATE NOCASE, id'):
        lessons.append({**dict(row), 'aliases': json.loads(row['aliases'])})
    return lessons


def teacher_lessons():
    with connect() as db:
        return _lesson_rows(db)


def save_teacher_lesson(fields, *, lesson_id=None, expected_revision=None):
    from .learning_notes import lookup_terms

    with connect() as db:
        db.execute('BEGIN IMMEDIATE')
        existing = _lesson_rows(db)
        revision = 1
        if lesson_id is not None:
            previous = next((entry for entry in existing if entry['id'] == lesson_id), None)
            if previous is None:
                raise KeyError(lesson_id)
            if previous['revision'] != expected_revision:
                raise LessonConflict('This lesson has changed. Refresh it before editing.')
            revision = previous['revision'] + 1
        for other in existing:
            if other['id'] != lesson_id and lookup_terms(fields) & lookup_terms(other):
                raise LessonConflict('A lesson already uses this topic or keyword. Choose a different one.')
        lesson_id = lesson_id or 'CSX-T-' + secrets.token_hex(8)
        db.execute('''INSERT INTO teacher_lessons(id, topic, aliases, explanation, hint, revision)
            VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET topic=excluded.topic,
            aliases=excluded.aliases, explanation=excluded.explanation,
            hint=excluded.hint, revision=excluded.revision''',
            (lesson_id, fields['topic'], json.dumps(fields['aliases'], ensure_ascii=False),
             fields['explanation'], fields['hint'], revision))
        return {'id': lesson_id, **fields, 'revision': revision}


def delete_teacher_lesson(lesson_id, expected_revision):
    with connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('DELETE FROM teacher_lessons WHERE id=? AND revision=?',
                          (lesson_id, expected_revision)).rowcount:
            if db.execute('SELECT 1 FROM teacher_lessons WHERE id=?', (lesson_id,)).fetchone():
                raise LessonConflict('This lesson has changed. Refresh it before removing it.')
            raise KeyError(lesson_id)


def policy_for(user):
    with connect() as db:
        row=db.execute('SELECT * FROM policies WHERE id=?',(user['policy_id'],)).fetchone()
        return dict(row) if row else None


def conversation(user,conversation_id=None):
    policy=policy_for(user)
    now=time.time()
    with connect() as db:
        db.execute('DELETE FROM conversations WHERE expires<=?',(now,))
        if conversation_id:
            row=db.execute('SELECT * FROM conversations WHERE id=? AND username=?',(conversation_id,user['username'])).fetchone()
            return dict(row) if row else None
        identifier=secrets.token_urlsafe(24)
        db.execute('INSERT INTO conversations VALUES(?,?,?,?,?,?)',(identifier,user['username'],policy['version'],'[]',0,now+CONVERSATION_SECONDS))
        return {'id':identifier,'username':user['username'],'policy_version':policy['version'],'categories':'[]','turn':0,'expires':now+CONVERSATION_SECONDS}


def commit_turn(user,conversation_id,previous_turn,policy,categories,result,elapsed):
    with connect() as db:
        # Serialize the final write; reject responses computed against stale policy/state.
        db.execute('BEGIN IMMEDIATE')
        current=db.execute('SELECT version FROM policies WHERE id=?',(policy['id'],)).fetchone()
        if not current or current['version']!=policy['version']:
            return False
        changed=db.execute('''UPDATE conversations SET categories=?,policy_version=?,turn=turn+1
            WHERE id=? AND username=? AND turn=? AND expires>?''',
            (json.dumps(sorted(categories)),policy['version'],conversation_id,user['username'],previous_turn,time.time())).rowcount
        if not changed:return False
        db.execute('INSERT INTO events(username,created,decision,reasons,categories,policy_version,redactions,elapsed_ms) VALUES(?,?,?,?,?,?,?,?)',
            (user['username'],time.time(),result['decision'],json.dumps(result['reason_codes']),json.dumps(sorted(categories)),policy['version'],result['privacy_redactions'],round(elapsed,2)))
        db.execute('DELETE FROM events WHERE created<?',(time.time()-7*86400,))
        return True
