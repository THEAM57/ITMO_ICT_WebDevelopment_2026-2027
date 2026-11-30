import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

base='http://127.0.0.1:8003'
results=[]
def request(method,path,data=None,token=None,expected=200):
    headers={'Accept':'application/json'}
    if data is not None: headers['Content-Type']='application/json'
    if token: headers['Authorization']='Token '+token
    req=Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
    try:
        with urlopen(req,timeout=10) as response:
            code=response.status
            payload=response.read()
    except HTTPError as response:
        code=response.code
        payload=response.read()
    results.append({'method':method,'path':path,'status':code,'expected':expected})
    assert code==expected, (path,code,payload.decode())
    return json.loads(payload) if payload else None
admin=request('POST','/auth/token/login/',{'username':'admin','password':'AirportDemo2026!'})['auth_token']
try:
    me=request('GET','/auth/users/me/',token=admin)
    assert me['username']=='admin'
    for resource in ['airlines','aircraft-types','aircraft','airports','routes','employees','employments','crews','crew-members','flights','transit-stops','clearances']:
        request('GET','/api/'+resource+'/',token=admin)
    flight=request('GET','/api/flights/',token=admin)['results'][0]
    for path in ['/api/analytics/popular-type/?route_id='+str(flight['route']),'/api/analytics/low-occupancy/?threshold=50','/api/analytics/flights/'+str(flight['id'])+'/free-seats/','/api/analytics/maintenance/','/api/analytics/employees/','/api/reports/fleet/','/practice/skills/','/practice/warriors/professions/','/practice/warriors/skills/']:
        request('GET',path,token=admin)
    student=request('POST','/auth/token/login/',{'username':'student','password':'AirportDemo2026!'})['auth_token']
    try:
        request('GET','/api/aircraft/',token=student)
        request('GET','/api/employees/',token=student,expected=403)
        request('GET','/api/employments/',token=student,expected=403)
        request('GET','/api/employees/me/',token=student,expected=404)
        request('POST','/api/airlines/',{'name':'Forbidden','code':'FB'},token=student,expected=403)
    finally:
        request('POST','/auth/token/logout/',{},token=student,expected=204)
    pilot=request('POST','/auth/token/login/',{'username':'pilot','password':'AirportDemo2026!'})['auth_token']
    try:
        profile=request('GET','/api/employees/me/',token=pilot)
        assert profile['username']=='pilot'
        request('GET','/api/employees/',token=pilot,expected=403)
        request('GET','/api/employments/',token=pilot,expected=403)
    finally:
        request('POST','/auth/token/logout/',{},token=pilot,expected=204)
finally:
    request('POST','/auth/token/logout/',{},token=admin,expected=204)
request('GET','/api/airlines/',expected=401)
output=Path(__file__).resolve().parent.parent/'evidence/http_smoke.json'
output.write_text(json.dumps({'checked_at':datetime.now(ZoneInfo('Europe/Moscow')).isoformat(),'base_url':base,'requests':results},ensure_ascii=False,indent=2)+'\n')
print('Проверены реальные HTTP-запросы:',len(results))
