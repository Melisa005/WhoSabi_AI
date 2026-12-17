import pytest
from generator import validate_profile_content
from schemas import ProfileInput, GeneratedText

@pytest.fixture
def electrician():
    return ProfileInput(provider_category='Artisan',profession='Electrician', skills=['Electrical wiring','Fault diagnosis'],
        services=['Electrical repairs'], location='Ikeja, Lagos', years_of_experience=5)

def test_rejects_unsupported_licence(electrician):
    text=GeneratedText(headline='Licensed Electrician in Ikeja',
        summary='Electrician based in Ikeja, Lagos offering electrical repairs.',
        skill_tags=['Electrical wiring'],service_descriptions=[{'service':'Electrical repairs','description':'Electrical repairs service offered by this electrician.'}],portfolio_captions=[])
    assert any('licensed' in x.lower() for x in validate_profile_content(electrician,text))

def test_rejects_missing_location(electrician):
    text=GeneratedText(headline='Electrician', summary='Electrician providing electrical repairs.',
        skill_tags=['Electrical wiring'],service_descriptions=[{'service':'Electrical repairs','description':'Electrical repairs service offered by this electrician.'}],portfolio_captions=[])
    assert any('location' in x.lower() for x in validate_profile_content(electrician,text))

def test_accepts_supported_profile(electrician):
    text=GeneratedText(headline='Electrician | Electrical Repairs',
        summary='Electrician based in Ikeja, Lagos with five years of experience in electrical wiring and fault diagnosis. Offers electrical repair services.',
        skill_tags=['Electrical wiring','Fault diagnosis'],service_descriptions=[{'service':'Electrical repairs','description':'Electrical repairs service offered by this electrician.'}],portfolio_captions=[])
    assert validate_profile_content(electrician,text)==[]

def test_rejects_invented_service():
    p=ProfileInput(provider_category='Artisan',profession='Hair Stylist',skills=['Braiding','Wig installation'],
        services=['Hair braiding','Wig installation'],location='Surulere, Lagos')
    text=GeneratedText(headline='Hair Stylist',summary='Hair Stylist based in Surulere, Lagos offering braiding, wig installation and hair colouring.',skill_tags=['Braiding','Wig installation'],service_descriptions=[{'service':'Hair braiding','description':'Hair braiding provided by this hair stylist.'},{'service':'Wig installation','description':'Wig installation provided by this hair stylist.'}],portfolio_captions=[])
    assert any('unsupported service' in x.lower() for x in validate_profile_content(p,text))

def test_accepts_supplied_service():
    p=ProfileInput(provider_category='Artisan',profession='Hair Stylist',skills=['Braiding','Wig installation'],
        services=['Hair braiding','Wig installation'],location='Surulere, Lagos')
    text=GeneratedText(headline='Hair Stylist',summary='Hair Stylist based in Surulere, Lagos offering hair braiding and wig installation.',skill_tags=['Braiding','Wig installation'],service_descriptions=[{'service':'Hair braiding','description':'Hair braiding provided by this hair stylist.'},{'service':'Wig installation','description':'Wig installation provided by this hair stylist.'}],portfolio_captions=[])
    assert validate_profile_content(p,text)==[]
