from app.vectors import VectorIndex


class _Model:
    def encode(self, values, **_kwargs):
        class _Vectors(list):
            def tolist(self):
                return list(self)

        return _Vectors([[0.1, 0.2] for _ in values])


class _Collection:
    def __init__(self):
        self.query_kwargs = None

    def count(self):
        return 2

    def query(self, **kwargs):
        self.query_kwargs = kwargs
        return {'ids': [['page-3']], 'distances': [[0.1]]}


def test_semantic_search_applies_document_and_page_filters(monkeypatch):
    index = VectorIndex()
    collection = _Collection()
    index._model = _Model()
    index._collection = collection
    monkeypatch.setattr(index, '_load', lambda: True)

    hits = index.search('path loss', ['document-a'], 5, page_number=3)

    assert hits[0].chunk_id == 'page-3'
    assert collection.query_kwargs['where'] == {
        '$and': [
            {'document_id': {'$in': ['document-a']}},
            {'page_number': 3},
        ]
    }
