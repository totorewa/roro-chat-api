from tinydb import TinyDB

db = TinyDB('data/src.json')
table = db.table('any')
runs = table.all()
for run in runs:
    minutes = int((run['verified_time'] % 3600) // 60)
    secs = int(run['verified_time'] % 60)
    time = int(f"{minutes}{secs:02}")
    if time == run['place']:
        print(run['place'], run['name'])