"""BM25 关键词检索(任务 3-08 的"关键词检索"部分)。"""
import math
import re

import jieba

_CJK = re.compile(r"[\u4e00-\u9fff]")


def tokenize(text: str) -> list[str]:
    """jiéba 分词,过滤标点与空白(保留汉字/字母/数字)。"""
    out = []
    for w in jieba.cut(text):
        w = w.strip()
        if w and (_CJK.search(w) or w.isalnum()):
            out.append(w)
    return out


class BM25:
    """标准 Okapi BM25(k1=1.5, b=0.75)。"""

    def __init__(self, corpus: list[list[str]]):
        self.corpus = corpus
        self.n_docs = max(1, len(corpus))
        self.doc_len = [len(d) for d in corpus]
        self.avgdl = sum(self.doc_len) / self.n_docs
        self.df: dict[str, int] = {}
        for doc in corpus:
            for term in set(doc):
                self.df[term] = self.df.get(term, 0) + 1

    def score(self, query_tokens: list[str], doc_tokens: list[str]) -> float:
        k1, b = 1.5, 0.75
        dl = len(doc_tokens)
        if dl == 0:
            return 0.0
        tf: dict[str, int] = {}
        for t in doc_tokens:
            tf[t] = tf.get(t, 0) + 1
        total = 0.0
        for q in set(query_tokens):
            df = self.df.get(q)
            if df is None:
                continue
            f = tf.get(q, 0)
            if f == 0:
                continue
            idf = math.log(1 + (self.n_docs - df + 0.5) / (df + 0.5))
            total += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / self.avgdl))
        return total
