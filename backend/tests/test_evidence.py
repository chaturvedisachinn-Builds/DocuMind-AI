from app.evidence import select, merge_page_evidence, compose_exact_evidence
from app.schemas import PageEvidence


def test_selects_exact_numeric_span_and_coordinates():
    row = {'chunk_id':'c1','document_id':'d1','page_number':2,'start_word_index':4,'end_word_index':8,'text':'Traineeship Program: 6 months payment INR 20,000','heading':'Traineeship Details:','text_blocks':'[{"text":"x"},{"text":"x"},{"text":"x"},{"text":"x"},{"text":"6"},{"text":"months"},{"text":"payment"},{"text":"INR"},{"text":"20,000"}]'}
    result = select('What is the duration and monthly payment?', [row])
    assert result[0]['start_word_index'] == 4
    assert result[0]['end_word_index'] == 8
    assert len(result[0]['highlight_rectangles']) == 5


def test_rejects_single_incidental_keyword_as_evidence():
    row = {'chunk_id':'c1','document_id':'d1','page_number':1,'start_word_index':0,'end_word_index':1,'text':'Company-paid insurance','heading':None,'text_blocks':'[{"text":"Company-paid"},{"text":"insurance"}]'}
    assert select('What is the founder name of the company?', [row]) == []


def test_exact_evidence_merge_does_not_duplicate_keyword_arguments():
    base = PageEvidence(chunk_id='chunk', document_id='document', filename='source.pdf', page_number=2, snippet='broad chunk', score=0.4, retrieval='hybrid').model_dump()
    exact = {'chunk_id':'chunk', 'document_id':'document', 'page_number':2, 'snippet':'exact sentence', 'evidence_id':'ev_stable', 'heading':'Details', 'start_word_index':10, 'end_word_index':14, 'highlight_rectangles':[{'text':'exact'}], 'selection_score':5.0}
    result = PageEvidence(**merge_page_evidence(base, exact))
    assert result.evidence_id == 'ev_stable'
    assert result.snippet == 'exact sentence'
    assert result.highlight_rectangles == [{'text':'exact'}]


def test_composition_excludes_unselected_broad_retrieval_evidence():
    broad = [
        PageEvidence(chunk_id='intro', document_id='d', filename='f', page_number=2, snippet='intro', score=.9, retrieval='hybrid'),
        PageEvidence(chunk_id='bullets', document_id='d', filename='f', page_number=2, snippet='bullets', score=.8, retrieval='hybrid'),
    ]
    exact = {'chunk_id':'bullets','document_id':'d','page_number':2,'snippet':'Handle client queries.','evidence_id':'ev_bullets','heading':'What You Will Do:','start_word_index':80,'end_word_index':85,'highlight_rectangles':[{'text':'Handle'}],'selection_score':9.0}
    result = compose_exact_evidence(broad, [exact])
    assert [item.chunk_id for item in result] == ['bullets']
    assert result[0].evidence_id == 'ev_bullets'
    assert result[0].highlight_rectangles == [{'text':'Handle'}]


def test_founder_question_requires_founder_evidence_not_company_mentions():
    row = {'chunk_id':'c1','document_id':'d1','page_number':1,'start_word_index':0,'end_word_index':2,'text':'Recruit CRM is a SaaS company.','heading':None,'text_blocks':'[{"text":"Recruit"},{"text":"CRM"},{"text":"company"}]'}
    assert select('Who is the founder of Recruit CRM?', [row]) == []


def test_exact_evidence_keeps_document_identity_and_coordinates_isolated():
    broad = [PageEvidence(chunk_id='a', document_id='doc-a', filename='a.pdf', page_number=1, snippet='A', score=.7, retrieval='hybrid'), PageEvidence(chunk_id='b', document_id='doc-b', filename='b.pdf', page_number=4, snippet='B', score=.8, retrieval='hybrid')]
    exact = {'chunk_id':'b','document_id':'doc-b','page_number':4,'snippet':'Document B evidence.','evidence_id':'ev_b','start_word_index':2,'end_word_index':4,'highlight_rectangles':[{'text':'Document'}],'selection_score':4.0}
    result = compose_exact_evidence(broad, [exact])
    assert len(result) == 1 and result[0].document_id == 'doc-b'
    assert result[0].page_number == 4 and result[0].highlight_rectangles == [{'text':'Document'}]


def _table_row(chunk_id, row, text):
    return {
        'chunk_id': chunk_id,
        'document_id': 'd1',
        'page_number': 1,
        'start_word_index': 0,
        'end_word_index': 10,
        'text': text,
        'heading': None,
        'kind': 'table',
        'text_blocks': '[]',
    }


def test_exact_table_parameter_row_is_prioritized_without_hardcoded_values():
    matching = _table_row(
        'matching',
        1,
        'Table 1, row 1: Diffraction Parameter: 2 | Gain (dB): -19.433',
    )
    other = _table_row(
        'other',
        2,
        'Table 1, row 2: Diffraction Parameter: 3 | Gain (dB): -16.000',
    )
    result = select('What is the gain for diffraction parameter v=2?', [other, matching])
    assert result[0]['chunk_id'] == 'matching'
    assert 'Gain (dB): -19.433' in result[0]['snippet']


def test_table_header_question_prefers_header_over_rows():
    header = _table_row(
        'header',
        0,
        'Table 1 on page 1. Column headers: Diffraction Parameter | Gain (dB)',
    )
    row = _table_row(
        'row',
        1,
        'Table 1, row 1: Diffraction Parameter: 2 | Gain (dB): -19.433',
    )
    result = select('What are the column headers?', [row, header])
    assert [item['chunk_id'] for item in result] == ['header']


def test_full_table_request_retains_all_rows_up_to_limit():
    rows = [
        _table_row(
            f'row-{index}',
            index,
            f'Table 1, row {index}: Parameter: {index} | Result: {index * 10}',
        )
        for index in range(1, 9)
    ]
    result = select('List all rows in the table.', rows, maximum=20)
    assert len(result) == 8


def test_graph_title_excludes_irrelevant_table_rows():
    graph = {
        'chunk_id': 'graph', 'document_id': 'd1', 'page_number': 1,
        'start_word_index': 0, 'end_word_index': 6,
        'text': 'Figure 1: Graph title (Knife-Edge Diffraction Gain)',
        'heading': None, 'kind': 'text', 'text_blocks': '[]',
    }
    table = _table_row(
        'table', 1,
        'Table 1, row 1: Diffraction Parameter: 2 | Gain (dB): -19.433',
    )
    result = select('What is the title of the graph?', [table, graph])
    assert [item['chunk_id'] for item in result] == ['graph']


def test_unanswerable_question_selects_no_evidence():
    row = {
        'chunk_id': 'c1', 'document_id': 'd1', 'page_number': 1,
        'start_word_index': 0, 'end_word_index': 2,
        'text': 'The document describes radio propagation.',
        'heading': None, 'kind': 'text', 'text_blocks': '[]',
    }
    assert select('What was the laboratory temperature?', [row]) == []
