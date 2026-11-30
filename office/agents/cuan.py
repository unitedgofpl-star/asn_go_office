"""Kaka Yance — memilih produk lynk.id yang relevan dan menyiapkan CTA penjualan."""
import re

from .. import llm


KATA_PRODUK = {"cpns": r"cpns|pppk|skd|\bcat\b|seleksi asn|twk|tiu|tkp|tes kompetensi",
               "naskah": r"surat|naskah|nota dinas|undangan|kop|arsip|tata naskah|sk kades|sk kepala"}


def pick_product(cfg, state, pillar_id, force=False, product_id=None, topic=None):
    prods = cfg.get("products", [])
    if not prods:
        return None
    if product_id:
        return next((p for p in prods if p["id"] == product_id), None)
    topic = topic if isinstance(topic, str) else str(topic or "")
    if topic:  # topik jelas menyangkut produk tertentu → pakai produk itu
        for pid, pat in KATA_PRODUK.items():
            if re.search(pat, topic, re.I):
                hit = next((p for p in prods if p["id"] == pid), None)
                if hit:
                    state.work("cuan", f"Menyiapkan CTA produk: {hit['name']}", status="idle" if not force else "working")
                    return hit
    matches = [p for p in prods if pillar_id in p.get("match_pillars", [])] or prods
    # rotasi agar tidak itu-itu saja
    n = state.d.setdefault("cuan_rot", 0)
    state.d["cuan_rot"] = n + 1
    p = matches[n % len(matches)]
    state.work("cuan", f"Menyiapkan CTA produk: {p['name']}", status="idle" if not force else "working")
    return p


def cta_line(cfg, product):
    """Satu baris ajakan beli untuk caption/Telegram."""
    hook = product.get("hook", "🛠 Butuh kerja lebih cepat?")
    info = (f"\nℹ️ Info: {product['url']}" if product.get("url") else "") + (f"\n🆓 Coba gratis: {product['demo']}" if product.get("demo") else "")
    return (f"{hook} {product['name']} — {product['price']}. "
            f"Beli lewat link di bio 👉 {cfg.get('lynk_url', '')}{info}")


def add_soft_cta(cfg, content, product):
    if not product:
        return content
    content["caption"] = content.get("caption", "") + "\n\n" + cta_line(cfg, product)
    return content


def promo_copy(cfg, state, product):
    """Teks broadcast singkat untuk WA/Telegram/Story."""
    state.work("cuan", f"Menulis copy promo {product['name']}")
    out = llm.ask(
        f"Tulis 3 versi copy promosi singkat (maks 60 kata/versi) untuk produk '{product['name']}' "
        f"seharga {product['price']}: {product['pitch']} "
        f"Versi 1 untuk Story IG, versi 2 untuk broadcast WhatsApp, versi 3 untuk komentar balasan. "
        f"Untuk siapa: {product.get('untuk', 'ASN & perangkat desa')}. "
        f"Sertakan link info {product['url']} dan link beli {product.get('beli') or cfg.get('lynk_url', '')}"
        + (f" serta demo gratis {product['demo']}" if product.get('demo') else "")
        + (f", dan WhatsApp admin wa.me/{cfg['whatsapp']} untuk tanya-tanya" if cfg.get('whatsapp') else "") + ". "
        "Bahasa Indonesia, tidak lebay, jangan mengaku resmi dari pemerintah/Kemendagri.")
    state.done("cuan", f"Copy promo {product['name']} siap")
    return out
