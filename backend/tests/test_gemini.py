from app.gemini import validate


def test_accepts_only_supplied_citations():
    answer, cited, abstained, error = validate({'answer':'Six months.','cited_evidence_ids':['ev_real'],'abstained':False}, {'ev_real'})
    assert answer == 'Six months.' and cited == ['ev_real'] and not abstained and error is None


def test_rejects_fabricated_citation():
    answer, cited, abstained, error = validate({'answer':'Guess','cited_evidence_ids':['ev_fake'],'abstained':False}, {'ev_real'})
    assert answer is None and cited == [] and not abstained and error == 'Gemini returned unknown evidence IDs.'


def test_accepts_explicit_abstention():
    answer, cited, abstained, error = validate({'answer':'','cited_evidence_ids':[],'abstained':True}, {'ev_real'})
    assert answer == '' and cited == [] and abstained and error is None
