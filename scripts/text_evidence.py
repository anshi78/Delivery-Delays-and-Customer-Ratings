"""Mechanism evidence from the written reviews.

The headline finding is an association: late orders are rated badly. This asks a
different question that association alone cannot answer -- when a late order is
rated 1 or 2 stars, does the customer actually complain about DELIVERY, or about
the product?  If delay is doing the work, late low-ratings should blame delivery
far more than on-time low-ratings do, and should blame the product no more.

Reviews are Brazilian Portuguese. Matching is done on accent-stripped lowercase
text, so "atraso" and "atrasada" both hit, whatever the accents.

Usage: python -I scripts/text_evidence.py [--db olist.db]
"""
import argparse, io, os, re, sqlite3, unicodedata

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s)

# Each pattern is deliberately narrow. Bare "prazo" and "entrega" are NOT used:
# "dentro do prazo" and "entrega rapida" are praise, and would invert the result.
DELIVERY = [
    r"\batras",                     # atraso, atrasado, atrasou, atrasada
    r"\batraz",                     # atrazo - common misspelling, seen in the data
    r"\bdemor",                     # demora, demorou, demorando
    r"\bnao (recebi|receber|recebemos|chegou|entregue|foi entregue|entregaram|entregam)\b",
    r"\bnunca (recebi|chegou)\b",
    r"\bainda (nao|n)\b.{0,20}\b(recebi|chegou|entregue|entregaram)\b",
    r"\bate (hoje|agora|o momento|a presente data)\b.{0,25}\b(nao|nada)\b",
    r"\b(fora|passou|passado|venceu|vencido|estourou)\b.{0,12}\b(prazo|data limite)\b",
    r"\bnao (cumpr|respeit)\w+\b.{0,25}\bprazo\b",   # nao cumpriu o prazo
    r"\bprazo\b.{0,15}\b(estourado|vencido|expirado|nao cumprido)\b",
    r"\bdata limite\b",
    r"\bquando (vao|vai|irao|pretendem)\b.{0,18}\b(entregar|chegar)\b",
    r"\b(estou|estamos|continuo|sigo)\b.{0,12}\b(esperando|aguardando)\b",
    r"\baguardando\b.{0,25}\b(entrega|produto|mercadoria|chegar|pedido)\b",
    r"\baguardo\b",                    # aguardo recebimento
    r"\bquanto tempo\b.{0,20}\b(espera|esperar|demora)\b",
    r"\bextraviad",                 # extraviado - lost in transit
    r"\bnao chegou\b",
    r"\bnao veio\b.{0,15}\bentrega\b",
]
PRODUCT = [
    r"\bquebrad",                   # quebrado, quebrada
    r"\bdanificad", r"\bavariad",
    r"\bdefeit",                    # defeito, defeituoso
    r"\b(veio|vieram|enviaram|mandaram)\b.{0,25}\b(errad|diferent|troc)",
    r"\bprodut\w*\b.{0,20}\b(errad|diferent)\b",
    r"\bfaltand", r"\bfalta\b", r"\bincomplet",
    r"\bnao (corresponde|confere)\b",
    r"\bma qualidade\b", r"\bpessima qualidade\b", r"\bqualidade ruim\b",
    r"\bfalsificad", r"\boriginal\b.{0,10}\bnao\b",
]
DEL_RE = [re.compile(p) for p in DELIVERY]
PRD_RE = [re.compile(p) for p in PRODUCT]

# A strict subset: the customer states the goods never arrived. On an order the
# data calls "delivered on time", that is a contradiction worth counting.
NON_RECEIPT = [
    r"\bnao recebi\b", r"\bnunca recebi\b", r"\bnao recebemos\b",
    r"\bnao (foi )?entregue\b", r"\bnao chegou\b", r"\bnao entregaram\b",
]
NR_RE = [re.compile(p) for p in NON_RECEIPT]

def flags(t):
    return (any(r.search(t) for r in DEL_RE),
            any(r.search(t) for r in PRD_RE),
            any(r.search(t) for r in NR_RE))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="olist.db")
    ap.add_argument("--sample", default="outputs/text_sample.txt")
    a = ap.parse_args()
    con = sqlite3.connect(a.db); con.text_factory = str

    rows = con.execute("""
        SELECT f.order_id, f.is_late, f.is_low_rating, r.review_score,
               o.review_comment_message
        FROM fact_delivery f
        JOIN review_dedup r  ON r.order_id = f.order_id
        JOIN order_reviews o ON o.review_id = r.review_id AND o.order_id = r.order_id
        WHERE o.review_comment_message IS NOT NULL
          AND TRIM(o.review_comment_message) <> ''
    """).fetchall()

    con.execute("DROP TABLE IF EXISTS text_evidence")
    con.execute("""CREATE TABLE text_evidence (
        order_id TEXT PRIMARY KEY, is_late INT, is_low_rating INT, review_score INT,
        mentions_delivery INT, mentions_product INT, claims_non_receipt INT)""")
    out, samples = [], []
    for oid, late, low, score, msg in rows:
        t = norm(msg)
        d, p, nr = flags(t)
        out.append((oid, late, low, score, int(d), int(p), int(nr)))
        samples.append((late, low, score, int(d), int(p), " ".join(msg.split()), int(nr)))
    con.executemany("INSERT OR REPLACE INTO text_evidence VALUES (?,?,?,?,?,?,?)", out)
    con.commit()
    print(f"classified {len(out):,} reviews that carry text")

    # a stratified sample, written to a file so the matching can be checked by eye
    os.makedirs(os.path.dirname(a.sample), exist_ok=True)
    import random; random.seed(7)
    with io.open(a.sample, "w", encoding="utf-8") as f:
        for lbl, cond in [
            ("LATE + low rating, FLAGGED as a delivery complaint",
             lambda r: r[0] == 1 and r[1] == 1 and r[3] == 1),
            ("LATE + low rating, NOT flagged  (checking what is missed)",
             lambda r: r[0] == 1 and r[1] == 1 and r[3] == 0),
            ("ON-TIME + low rating, FLAGGED as delivery (checking false positives)",
             lambda r: r[0] == 0 and r[1] == 1 and r[3] == 1),
            ("ON-TIME + low rating, claims the parcel NEVER ARRIVED",
             lambda r: r[0] == 0 and r[1] == 1 and r[6] == 1),
        ]:
            pool = [r for r in samples if cond(r)]
            f.write(f"\n{'='*78}\n{lbl}  (n={len(pool):,})\n{'='*78}\n")
            for r in random.sample(pool, min(20, len(pool))):
                f.write(f"[{r[2]}*] delivery={r[3]} product={r[4]}  {r[5][:190]}\n")
    print(f"wrote sample for manual checking: {a.sample}")

if __name__ == "__main__":
    main()
