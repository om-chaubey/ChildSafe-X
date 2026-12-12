"""Private local provider settings. Public status never includes the key."""
import json
import os
import re
from tempfile import NamedTemporaryFile
from pathlib import Path
from . import school_store


def _stored_settings():
    path=school_store.DATA_DIR/'ai_settings.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def read_private():
    data = _stored_settings()
    return {'enabled':bool(data.get('enabled',False)) and os.getenv('CHILDSAFE_FORCE_OFFLINE')!='1',
        'model':data.get('model','gpt-5-mini'),'api_key':data.get('api_key') or os.getenv('OPENAI_API_KEY','').strip()}


def status():
    data=read_private()
    return {'provider':'OpenAI','enabled':data['enabled'],'model':data['model'],'key_configured':bool(data['api_key']),
        'mode':'online-ready' if data['enabled'] and data['api_key'] else 'offline',
        'note':'Ready means configured, not verified. The first successful answer is labelled live-model. Project notes are AI-authored and need team review.'}


def save(enabled,model,key):
    if not re.fullmatch(r'[a-zA-Z0-9._:-]{1,100}',model):raise ValueError('Enter a valid model name.')
    saved_key = key.strip() or _stored_settings().get('api_key', '')
    chosen = saved_key or os.getenv('OPENAI_API_KEY', '').strip()
    if chosen and (len(chosen)<20 or len(chosen)>512 or any(c.isspace() for c in chosen)):
        raise ValueError('The key format is invalid. Copy it again from your provider account.')
    if enabled and not chosen:raise ValueError('Add your OpenAI API key before enabling online generation.')
    school_store.DATA_DIR.mkdir(parents=True,exist_ok=True)
    path=school_store.DATA_DIR/'ai_settings.json'
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=school_store.DATA_DIR,
                           prefix='ai_settings-', suffix='.tmp', delete=False) as temp:
        json.dump({'enabled': enabled, 'model': model, 'api_key': saved_key}, temp)
    try:
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return status()
