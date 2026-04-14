def test_app_starts(client):
    response = client.get("/")
    assert response.status_code == 200


def test_extract_page_loads(client):
    response = client.get("/extract")
    assert response.status_code == 200


def test_youtube_page_loads(client):
    response = client.get("/youtube")
    assert response.status_code == 200


def test_rss_reader_loads(client):
    response = client.get("/rss")
    assert response.status_code == 200


def test_feeds_page_loads(client):
    response = client.get("/feeds")
    assert response.status_code == 200
