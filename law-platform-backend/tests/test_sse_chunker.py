"""SSE 文本切块器单测：标点切分、长度阈值、时间阈值、flush 残留"""
from app.services.sse import TextChunker


def test_no_emit_for_short_text_without_punctuation():
    chunker = TextChunker(max_chars=50, max_interval=10, clock=lambda: 0.0)
    assert chunker.feed('你好') == []


def test_emit_on_punctuation():
    chunker = TextChunker(max_chars=50, max_interval=10, clock=lambda: 0.0)
    assert chunker.feed('第一句。') == ['第一句。']


def test_emit_on_max_chars():
    chunker = TextChunker(max_chars=5, max_interval=10, clock=lambda: 0.0)
    assert chunker.feed('一二三四五') == ['一二三四五']


def test_emit_on_time_interval():
    now = {'t': 0.0}
    chunker = TextChunker(max_chars=50, max_interval=0.5, clock=lambda: now['t'])
    assert chunker.feed('正在思考', now=0.0) == []
    assert chunker.feed('中的内容', now=1.0) == ['正在思考中的内容']


def test_multiple_punctuation_in_one_feed():
    chunker = TextChunker(max_chars=50, max_interval=10, clock=lambda: 0.0)
    chunks = chunker.feed('第一句。第二句；')
    assert chunks == ['第一句。', '第二句；']


def test_flush_returns_remainder():
    chunker = TextChunker(max_chars=50, max_interval=10, clock=lambda: 0.0)
    chunker.feed('没有标点')
    assert chunker.flush() == '没有标点'
    assert chunker.flush() == ''


def test_newlines_are_stripped():
    chunker = TextChunker(max_chars=50, max_interval=10, clock=lambda: 0.0)
    assert chunker.feed('第一行\n') == ['第一行']


def test_long_stream_never_loses_content():
    chunker = TextChunker(max_chars=8, max_interval=10, clock=lambda: 0.0)
    text = '甲乙丙丁戊己庚辛壬癸。子丑寅卯辰巳午未申酉。'
    out = []
    for char in text:
        out.extend(chunker.feed(char))
    out.append(chunker.flush())
    assert ''.join(out) == text.replace('\n', '')
