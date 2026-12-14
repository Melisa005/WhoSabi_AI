"""Regression tests for WhoSabi revised PRD FR2/FR3."""
import io
import json
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
import generator
from api import app
from schemas import ProfileInput, GeneratedText

ARTISAN = dict(provider_category='Artisan', profession='Fashion Designer',
               skills=['Tailoring'], services=['Clothing alterations'], location='Yaba, Lagos',
               rough_notes='I help with alterations',
               portfolio_items=[{'item_id':'look_01','description':'Blue dress with adjusted hem'}])
DIGITAL = dict(provider_category='Digital Freelancer', profession='UI/UX Designer',
               skills=['Wireframing'], services=['Website wireframes'], location='Abuja',
               portfolio_items=[{'item_id':'design_02','description':'Mobile app wireframe for booking screens'}])

@pytest.mark.parametrize('data', [ARTISAN, DIGITAL])
def test_category_specific_draft_fields(data):
    output = generator.generate_profile(ProfileInput(**data))
    assert output.status == 'draft'
    assert [x.service for x in output.service_descriptions] == data['services']
    assert [x.portfolio_item_id for x in output.portfolio_captions] == [p['item_id'] for p in data['portfolio_items']]
    assert data['location'] in output.summary


def test_category_is_required():
    with pytest.raises(ValidationError):
        ProfileInput(**{k:v for k,v in ARTISAN.items() if k != 'provider_category'})


def test_third_category_is_rejected():
    with pytest.raises(ValidationError):
        ProfileInput(**{**ARTISAN, 'provider_category':'Agency'})


def test_duplicate_portfolio_ids_are_rejected():
    p = dict(ARTISAN)
    p['portfolio_items'] = [ARTISAN['portfolio_items'][0]] * 2
    with pytest.raises(ValidationError):
        ProfileInput(**p)


def test_generated_extra_service_is_rejected():
    p = ProfileInput(**ARTISAN)
    output = generator.template_profile(p).model_dump()
    output['service_descriptions'].append({'service':'Bridal styling', 'description':'Provides bridal styling services.'})
    assert 'Service descriptions' in ' '.join(generator.validate_profile_content(p, GeneratedText(**output)))


def test_generated_fake_portfolio_item_is_rejected():
    p = ProfileInput(**ARTISAN)
    output = generator.template_profile(p).model_dump()
    output['portfolio_captions'][0]['portfolio_item_id'] = 'unknown_item'
    assert 'Portfolio caption' in ' '.join(generator.validate_profile_content(p, GeneratedText(**output)))


def test_no_photos_produces_no_captions():
    p = ProfileInput(**{**DIGITAL, 'portfolio_items':[]})
    assert generator.template_profile(p).portfolio_captions == []


def test_revised_api_returns_draft(monkeypatch):
    monkeypatch.setenv('PROFILE_GENERATOR', 'template')
    response = TestClient(app).post(
    '/api/v1/profiles/generate',
    json=DIGITAL,
    headers={
        "X-API-Key": "whosabi-test-key-not-for-production"
    }
)
    assert response.status_code == 200
    body = response.json()
    assert body['status'] == 'draft'
    assert 'service_descriptions' in body and 'portfolio_captions' in body


def test_ollama_retry_on_wrong_service(monkeypatch):
    p = ProfileInput(**DIGITAL)
    count = 0
    def fake_open(request, timeout=120):
        nonlocal count
        count += 1
        bad = generator.template_profile(p).model_dump()
        if count == 1:
            bad['service_descriptions'][0]['service'] = 'Mobile application development'
        content = json.dumps({'message':{'content':json.dumps(bad)}}).encode()
        return io.BytesIO(content)
    monkeypatch.setattr(generator, 'urlopen', fake_open)
    result = generator.generate_profile_ollama(p)
    assert count == 2
    assert result.generator == 'llm'
    assert any('regenerated' in w for w in result.warnings)
