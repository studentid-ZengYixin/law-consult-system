"""
SSE 文本切块器

为什么需要它：
    LLM 的流式响应是按 token 返回的，粒度可能只有 1 个字。如果直接透传给前端，
    前端会触发高频的响应式重排与滚动，长回答下明显卡顿，且 SSE 帧数量会放大数倍。
    这里按「标点 / 长度 / 时间」三重条件合并后再下发，兼顾首字延迟与渲染性能。

抽成独立模块的目的：把可测逻辑从网络协程里剥离，便于单测边界条件。
"""
import time

DEFAULT_PUNCTUATION = '。！？；：、\n.!?;:'


class TextChunker:
    """
    用法：
        chunker = TextChunker()
        for token in llm_stream:
            for chunk in chunker.feed(token):
                yield chunk
        tail = chunker.flush()
    """

    def __init__(self, max_chars=50, max_interval=0.5, punctuation=DEFAULT_PUNCTUATION, clock=None):
        self.max_chars = max(1, int(max_chars))
        self.max_interval = float(max_interval)
        self.punctuation = punctuation
        self._clock = clock or time.monotonic
        self.buffer = ''
        self._last_emit = self._clock()

    def feed(self, text, now=None):
        """追加一段增量文本，返回本次应当下发的块列表"""
        if text:
            # 保留换行符作为切块信号（段落边界），只清理回车
            self.buffer += text.replace('\r', '')
        if not self.buffer:
            return []

        now = self._clock() if now is None else now
        chunks = []

        while self.buffer:
            cut = self._find_punctuation(self.buffer)
            if cut > 0:
                chunks.append(self.buffer[:cut].strip())
                self.buffer = self.buffer[cut:]
                self._last_emit = now
                continue
            break

        if not self.buffer:
            return [c for c in chunks if c]

        if len(self.buffer) >= self.max_chars:
            chunks.append(self.buffer.strip())
            self.buffer = ''
            self._last_emit = now
        elif now - self._last_emit >= self.max_interval:
            chunks.append(self.buffer.strip())
            self.buffer = ''
            self._last_emit = now

        return [c for c in chunks if c]

    def flush(self):
        """流结束时吐出残余文本"""
        tail = self.buffer.strip()
        self.buffer = ''
        self._last_emit = self._clock()
        return tail

    def _find_punctuation(self, text):
        """返回第一个标点之后的位置（含标点），没有则返回 0"""
        best = 0
        for char in self.punctuation:
            idx = text.find(char)
            if idx != -1:
                pos = idx + 1
                if best == 0 or pos < best:
                    best = pos
        return best
