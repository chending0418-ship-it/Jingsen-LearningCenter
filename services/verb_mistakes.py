"""Private, per-blank first errors for the shared verb practice."""
from ast import literal_eval
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import secrets

from database import database_for_data_root


@lru_cache(maxsize=1)
def _bank():
    # bank.js contains two data-only arrays of string literals. Read only these
    # literals, never run JS. The parity test checks every rotation against JS.
    source = (Path(__file__).resolve().parents[1] / 'static/verb_forms/bank.js').read_text(encoding='utf-8')

    def array(name):
        return literal_eval(source.split(f'export const {name} = ', 1)[1].split(';\n', 1)[0])

    forms = {base: (past, pp) for base, past, pp, *_ in array('verbs')}
    pairs = [re.findall(r'{([a-z]+):(past|pp|was)}', text) for text in array('pairs')]
    return forms, pairs


def answer_key(sequence):
    """Mirror practice.js selection, ignoring display order. Each base occurs once."""
    forms, pairs = _bank()
    key = {}
    for slot in range(6):
        position = sequence * 6 + slot
        pair = pairs[position * 23 % len(pairs)]
        for index, (base, form) in enumerate(pair):
            if slot % 2 == 0:
                swap = position // (2 * len(pairs)) % 2
                form = 'pp' if index != swap else ('were' if base == 'be' else 'past')
            elif slot == 3:
                form = 'pp'
            accepted = form if form in ('was', 'were') else forms[base][int(form == 'pp')]
            key[base] = {'form': '过去分词' if form == 'pp' else '过去式', 'answers': accepted.split('/')}
    if len(key) != 12:
        raise ValueError("题组不完整")
    return key


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue_sheet():
    token = secrets.token_urlsafe(32)
    with database_for_data_root().transaction() as db:
        row = db.execute("""
            INSERT INTO app_state (key, value, updated_at)
            VALUES ('verb_forms_sequence_v1', '1', CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE
                SET value = CAST(value AS INTEGER) + 1, updated_at = CURRENT_TIMESTAMP
            RETURNING value
        """).fetchone()
        sequence = int(row['value'])
        # Unused write permits can expire. Never purge a recorded mistake.
        db.execute("""DELETE FROM verb_form_sheets
                      WHERE issued_at < datetime('now', '-30 days')
                        AND NOT EXISTS (SELECT 1 FROM verb_form_mistakes m
                                        WHERE m.sequence = verb_form_sheets.sequence)""")
        db.execute("""INSERT INTO verb_form_sheets(sequence, token_hash, key_json)
                      VALUES (?, ?, ?)""", (sequence, _digest(token), json.dumps(answer_key(sequence))))
    return sequence, token


def record_mistakes(sequence, token, mistakes, corrections, first_at):
    """Every retry carries the original wrong blanks, including after corrections."""
    with database_for_data_root().transaction() as db:
        sheet = db.execute("""SELECT key_json, issued_at FROM verb_form_sheets
                              WHERE sequence=? AND token_hash=?""", (sequence, _digest(token))).fetchone()
        if not sheet:
            raise LookupError("无法核对本组练习")
        key = json.loads(sheet['key_json'])
        if not (corrections.keys() <= mistakes.keys() <= key.keys()):
            raise ValueError("错题与本组练习不符")
        now = datetime.now(timezone.utc)
        issued = datetime.fromisoformat(sheet['issued_at']).replace(tzinfo=timezone.utc)
        # Keep the initial submission time on delayed sync, allowing clock drift.
        if first_at is None or not (issued - timedelta(minutes=1) <= first_at <= now):
            first_at = now
        existing = {r['base']: r['first_answer'] for r in db.execute(
            'SELECT base, first_answer FROM verb_form_mistakes WHERE sequence=?', (sequence,))}
        if existing and existing != mistakes:
            raise ValueError("首次错答已经保存")
        for base, answer in mistakes.items():
            accepted = key[base]['answers']
            if not answer.strip() or answer.strip().lower() in accepted:
                raise ValueError("只能记录首次答错的空格")
            if base in corrections and corrections[base].strip().lower() not in accepted:
                raise ValueError("订正答案有误")
            if not existing:
                db.execute("""INSERT INTO verb_form_mistakes(sequence, base, first_answer, first_at)
                              VALUES (?, ?, ?, ?)""", (sequence, base, answer, first_at.astimezone(timezone.utc).isoformat()))
            if base in corrections:
                db.execute("""UPDATE verb_form_mistakes SET corrected_at=?
                              WHERE sequence=? AND base=? AND corrected_at IS NULL""",
                           (now.isoformat(), sequence, base))


def mistake_history():
    with database_for_data_root().read() as db:
        rows = db.execute("""SELECT m.*, s.key_json FROM verb_form_mistakes m
                             JOIN verb_form_sheets s USING (sequence)
                             ORDER BY first_at DESC, sequence DESC, base""")
        result = []
        for row in rows:
            record = dict(row)
            record.update(json.loads(record.pop('key_json'))[record['base']])
            result.append(record)
    return result
