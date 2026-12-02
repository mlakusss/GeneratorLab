import re
import pytest
from itertools import islice
from math import pi
from generators import circle_areas, emails, two_digit_numbers, InputError
from benchmark import sequential_emails, parallel_emails, jobs

def test_areas():
    assert list(islice(circle_areas(), 5)) == [pi*r**2 for r in range(10,15)]
    assert len(list(circle_areas())) == 91

@pytest.mark.parametrize('a,b', [(-1,5),(100,10),(1.2,5)])
def test_invalid_radius(a,b):
    with pytest.raises(InputError): circle_areas(a,b)

def test_emails():
    g = emails(42)
    assert all(re.fullmatch(r'[a-zA-Z0-9_]{8}@mail\.ru', next(g)) for _ in range(1000))

@pytest.mark.parametrize('text,result', [('1 -99 99 100 -100 10 -10 9 -9 0',[-99,99,10,-10]),('1 2 3',[]),('25 25',[25,25])])
def test_filter(text,result):
    assert two_digit_numbers(text)==result

@pytest.mark.parametrize('text',['','  ','1 a','2.5'])
def test_invalid_input(text):
    with pytest.raises(InputError): two_digit_numbers(text)

def test_parallel():
    assert list(sequential_emails(20001)) == list(parallel_emails(20001))

def test_invalid_jobs():
    with pytest.raises(InputError): jobs(0,2)
