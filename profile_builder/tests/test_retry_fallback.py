import io
import json
import pytest
import generator
from schemas import ProfileInput

@pytest.fixture
def electrician():
    return ProfileInput(provider_category='Artisan',profession='Electrician',skills=['Electrical wiring','Fault diagnosis'],
        services=['Electrical repairs'],location='Ikeja, Lagos',years_of_experience=5)

def make_response(headline,summary):
    data={'headline':headline,'summary':summary,'skill_tags':['Electrical wiring','Fault diagnosis'], 'service_descriptions':[{'service':'Electrical repairs','description':'Electrical repairs service offered by this electrician.'}], 'portfolio_captions':[]}
    return io.BytesIO(json.dumps({'message':{'content':json.dumps(data)}}).encode('utf-8'))

def test_first_attempt_succeeds(monkeypatch,electrician):
    calls=[]
    def fake_urlopen(request,timeout=120):
        calls.append(request)
        return make_response('Electrician | Electrical Repairs',
            'Electrician based in Ikeja, Lagos offering electrical repairs, wiring and fault diagnosis.')
    monkeypatch.setattr(generator,'urlopen',fake_urlopen)
    result=generator.generate_profile_ollama(electrician)
    assert result.generator=='llm' and result.status=='draft' and len(calls)==1

def test_retry_succeeds(monkeypatch,electrician):
    requests=[]
    def fake_urlopen(request,timeout=120):
        requests.append(json.loads(request.data))
        if len(requests)==1:
            return make_response('Licensed Electrician','Licensed Electrician based in Ikeja, Lagos providing electrical repairs.')
        return make_response('Electrician | Electrical Repairs','Electrician based in Ikeja, Lagos offering electrical repairs and fault diagnosis.')
    monkeypatch.setattr(generator,'urlopen',fake_urlopen)
    result=generator.generate_profile_ollama(electrician)
    assert len(requests)==2 and result.generator=='llm' and result.status=='draft'
    assert 'Licensed' not in result.headline
    assert any('regenerated' in x.lower() for x in result.warnings)
    assert any('failed validation' in m['content'].lower() for m in requests[1]['messages'])

def test_fallback_after_two_failures(monkeypatch,electrician):
    calls=[]
    def fake_urlopen(request,timeout=120):
        calls.append(request)
        return make_response('Certified Expert Electrician','Certified expert Electrician based in Ikeja, Lagos offering electrical repairs.')
    monkeypatch.setattr(generator,'urlopen',fake_urlopen)
    result=generator.generate_profile_ollama(electrician)
    assert len(calls)==2 and result.generator=='template' and result.status=='draft'
    assert 'Certified' not in result.headline and 'Expert' not in result.headline
    assert any('template' in x.lower() for x in result.warnings)
