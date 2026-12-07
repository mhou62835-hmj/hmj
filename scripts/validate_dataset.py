import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = json.loads((root / 'backend/data/learning_content.json').read_text(encoding='utf-8'))
ids = {t['id'] for t in data['topics']}
assert len(ids) == len(data['topics']), 'duplicate topic id'
qids = set()
for topic in data['topics']:
    assert topic['grade'].startswith('G')
    assert all(parent in ids for parent in topic['prerequisites']), f"missing prerequisite for {topic['id']}"
for q in data['questions']:
    assert q['id'] not in qids, 'duplicate question id'
    qids.add(q['id'])
    assert q['topicId'] in ids
    assert 0 <= q['answerIndex'] < len(q['choices'])
    assert q['source'] and q['licenseStatus']
print(f"OK: {len(ids)} topics, {len(qids)} original demo questions; prerequisite references valid.")
