import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from api import app
from generator import generate_profile
from schemas import ProfileInput

EXAMPLE = {
    'provider_category': 'Artisan',
    'profession': 'Fashion Designer',
    'skills': ['Bridal wear', 'Ankara outfits', 'Alterations'],
    'services': ['Custom tailoring', 'Clothing alterations'],
    'location': 'Yaba, Lagos',
    'years_of_experience': 6,
}

def test_template_returns_draft():
    result = generate_profile(ProfileInput(**EXAMPLE))
    assert result.status == 'draft'
    assert result.generator == 'template'
    assert 'Yaba, Lagos' in result.summary
    assert '6 years' in result.summary

def test_missing_experience_not_invented():
    data = {k:v for k,v in EXAMPLE.items() if k != 'years_of_experience'}
    result = generate_profile(ProfileInput(**data))
    assert 'years of experience' not in result.summary

def test_blank_profession_rejected():
    with pytest.raises(ValidationError):
        ProfileInput(**{**EXAMPLE, 'profession':'  '})

def test_duplicate_skills_rejected():
    with pytest.raises(ValidationError):
        ProfileInput(**{**EXAMPLE, 'skills':['Tailoring','tailoring']})

def test_api_response(monkeypatch):
    monkeypatch.setenv("PROFILE_GENERATOR", "template")
    client = TestClient(app)
    r = client.post(
    '/api/v1/profiles/generate',
    json=EXAMPLE,
    headers={
        "X-API-Key": "whosabi-test-key-not-for-production"
    }
)
    assert r.status_code == 200
    assert r.json()['status'] == 'draft'

def test_api_validation():
    client = TestClient(app)
    r = client.post(
    '/api/v1/profiles/generate',
    json={
        **EXAMPLE,
        'years_of_experience': -1
    },
    headers={
        "X-API-Key": "whosabi-test-key-not-for-production"
    }
)
    assert r.status_code == 422
