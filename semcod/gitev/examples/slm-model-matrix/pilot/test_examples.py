
def test_examples():
    from logic import ticket_id, parse_log, unique, batches, retry_delay
    assert ticket_id('ticket-9') == 9
    assert ticket_id('ticket-９') is None
    assert ticket_id(' ticket-9') is None
    assert parse_log('a="one two" b=x=y') == {'a':'one two','b':'x=y'}
    assert batches([1,2,3],2) == [[1,2],[3]]
    assert unique([[1],[],[1]]) == [[1],[]]
    assert retry_delay(1000000000000,1,3) == 3
    assert retry_delay(8,0,10) == 0
