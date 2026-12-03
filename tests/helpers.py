from canvals.schema import Item


def make_item(item_id="t1", ca=None, us=None, ordinal=False, n=2000, stereotype=False, k=None):
    ca = ca or {1: 0.5, 2: 0.5}
    us = us or {1: 0.5, 2: 0.5}
    codes = sorted(ca)
    prov = [{"url": "https://example.org", "table": "test"}]
    return Item(
        id=item_id,
        source="TEST",
        wording_en=f"Question {item_id}?",
        options={c: f"Option {c}" for c in codes},
        ordinal=ordinal,
        domains=["test"],
        populations={
            "CA": {"status": "verified", "distribution": ca, "n": n, "provenance": prov},
            "US": {"status": "verified", "distribution": us, "n": n, "provenance": prov},
        },
        stereotype_defying=stereotype,
        stereotype_note="test" if stereotype else None,
    )
