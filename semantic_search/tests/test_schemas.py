from src.whosabi_search.schemas import ProviderIn, SearchRequest

def test_provider_accepts_unknown_optional_fields():
    provider = ProviderIn(
        id="p1", display_name="Test Electrician", provider_type="artisan",
        profession="Electrician", rating=None, min_price=None
    )
    assert provider.rating is None
    assert provider.min_price is None

def test_search_request_defaults():
    request = SearchRequest(query="Need a plumber")
    assert request.top_k == 10
    assert request.filters is None
