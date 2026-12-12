"""WhoSabi FR3: structured input and AI-generated drafts. No publishing here."""
from typing import Literal
from pydantic import BaseModel, Field, field_validator

Tone = Literal['professional', 'friendly', 'concise']
ProviderCategory = Literal['Artisan', 'Digital Freelancer']

class PortfolioItem(BaseModel):
    """Provider-supplied work information; this API does NOT inspect image pixels."""
    item_id: str = Field(min_length=1, max_length=80, pattern=r'^[A-Za-z0-9_-]+$')
    description: str = Field(min_length=3, max_length=500)

    @field_validator('description')
    @classmethod
    def strip_description(cls, v):
        if not v.strip():
            raise ValueError('Portfolio description cannot be blank')
        return v.strip()

class ProfileInput(BaseModel):
    provider_category: ProviderCategory
    profession: str = Field(min_length=2, max_length=80)
    skills: list[str] = Field(min_length=1, max_length=12)
    services: list[str] = Field(min_length=1, max_length=12)
    location: str = Field(min_length=2, max_length=120)
    years_of_experience: int | None = Field(default=None, ge=0, le=70)
    specialization: str | None = Field(default=None, max_length=160)
    rough_notes: str | None = Field(default=None, max_length=1500)
    portfolio_items: list[PortfolioItem] = Field(default_factory=list, max_length=8)
    tone: Tone = 'professional'

    @field_validator('profession', 'location', 'specialization', 'rough_notes')
    @classmethod
    def strip_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError('Field cannot be blank')
        return value

    @field_validator('skills', 'services')
    @classmethod
    def check_terms(cls, terms):
        cleaned = [x.strip() for x in terms]
        if any(not x or len(x) > 80 for x in cleaned):
            raise ValueError('Each item must be non-empty and at most 80 characters')
        if len(set(t.casefold() for t in cleaned)) != len(cleaned):
            raise ValueError('Duplicate items are not permitted')
        return cleaned

    @field_validator('portfolio_items')
    @classmethod
    def unique_portfolio_ids(cls, items):
        ids = [x.item_id for x in items]
        if len(ids) != len(set(ids)):
            raise ValueError('Portfolio item IDs must be unique')
        return items

class ServiceDescription(BaseModel):
    service: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=10, max_length=500)

class PortfolioCaption(BaseModel):
    portfolio_item_id: str = Field(min_length=1, max_length=80)
    caption: str = Field(min_length=3, max_length=400)

class GeneratedText(BaseModel):
    headline: str = Field(min_length=5, max_length=130)
    summary: str = Field(min_length=20, max_length=1000)
    skill_tags: list[str] = Field(min_length=1, max_length=12)
    service_descriptions: list[ServiceDescription]
    portfolio_captions: list[PortfolioCaption]

class ProfileDraft(GeneratedText):
    status: Literal['draft'] = 'draft'
    generator: Literal['template', 'llm']
    warnings: list[str] = Field(default_factory=list)
