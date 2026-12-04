"""FICTIONAL sample data so the site can be previewed without network access or an API key.

Outlets are named "Demo Outlet A/B/C" on purpose: we never attribute invented
headlines to real news organisations.
"""
import json

from .db import now_iso

DEMO_STORIES = [
    {
        "articles": [
            ("Demo Outlet A", "ne", "सडक विस्तारको काम तीन महिनादेखि रोकियो, स्थानीय आक्रोशित", "ठेकेदारले भुक्तानी नपाएको भन्दै काम रोकेको जनाएका छन्।"),
            ("Demo Outlet B", "ne", "यस्तो लापरबाही! सडक खन्यो, अनि ठेकेदार बेपत्ता", "स्थानीयले धुलोले दैनिकी कष्टकर भएको बताए।"),
            ("Demo Outlet C", "ne", "भुक्तानी विवादमा सडक निर्माण ठप्प", "नगरपालिकाले बिल जाँचपछि भुक्तानी दिने जनाएको छ।"),
        ],
        "summary": {
            "headline_ne": "भुक्तानी विवादका कारण सडक विस्तार तीन महिनादेखि रोकिएको",
            "headline_en": "Road widening halted for three months over payment dispute",
            "bullets": [
                {"text_ne": "सडक विस्तारको काम तीन महिनादेखि रोकिएको छ।", "text_en": "Road widening work has been stopped for three months.", "type": "established", "sources": ["Demo Outlet A", "Demo Outlet C"]},
                {"text_ne": "ठेकेदारका अनुसार भुक्तानी नपाएकाले काम रोकिएको हो।", "text_en": "According to the contractor, work stopped because payments were not made.", "type": "claim", "sources": ["Demo Outlet A"]},
                {"text_ne": "नगरपालिकाले बिल जाँचपछि भुक्तानी दिने जनाएको छ।", "text_en": "The municipality said it will pay after checking the bills.", "type": "claim", "sources": ["Demo Outlet C"]},
            ],
            "disagreements": [
                {"text_ne": "एउटा माध्यमले ठेकेदार 'बेपत्ता' भएको लेख्यो, अर्कोले ठेकेदारको भनाइ उद्धृत गर्‍यो।", "text_en": "One outlet says the contractor has 'disappeared'; another quotes the contractor."}
            ],
            "ratings": [1, 3, 0],
            "reasons": [
                ("'आक्रोशित' ले भावना जोड्छ तर तथ्य मिल्छ।", "'Outraged' adds emotion but matches the facts."),
                ("विस्मयादिबोधक र 'बेपत्ता' भन्ने दाबी अन्य स्रोतले पुष्टि गर्दैनन्।", "Exclamation and the 'disappeared' claim are not supported by other sources."),
                ("सीधा र तथ्यपरक।", "Plain and factual."),
            ],
            "sensitive": False,
            "sensitive_reason": "",
        },
        "owner_interest": False,
    },
    {
        "articles": [
            ("Demo Outlet A", "ne", "नदीजन्य पदार्थ उत्खननको नयाँ मापदण्ड सार्वजनिक", "मन्त्रालयले वातावरणीय अध्ययन अनिवार्य गरेको छ।"),
            ("Demo Outlet B", "ne", "क्रसर व्यवसायीलाई कडाइ, उद्योग बन्द हुने खतरा", "व्यवसायीले मापदण्ड अव्यावहारिक भएको बताएका छन्।"),
        ],
        "summary": {
            "headline_ne": "नदीजन्य पदार्थ उत्खननका लागि नयाँ मापदण्ड जारी, वातावरणीय अध्ययन अनिवार्य",
            "headline_en": "New rules for river material extraction issued; environmental study made mandatory",
            "bullets": [
                {"text_ne": "मन्त्रालयले नदीजन्य पदार्थ उत्खननको नयाँ मापदण्ड सार्वजनिक गरेको छ।", "text_en": "The ministry has published new rules for extracting river materials.", "type": "established", "sources": ["Demo Outlet A", "Demo Outlet B"]},
                {"text_ne": "नयाँ मापदण्डले वातावरणीय अध्ययन अनिवार्य गरेको छ।", "text_en": "The new rules make an environmental study mandatory.", "type": "claim", "sources": ["Demo Outlet A"]},
                {"text_ne": "क्रसर व्यवसायीहरूका अनुसार मापदण्ड अव्यावहारिक छ।", "text_en": "According to crusher operators, the rules are impractical.", "type": "claim", "sources": ["Demo Outlet B"]},
            ],
            "disagreements": [],
            "ratings": [0, 2],
            "reasons": [
                ("सीधा र तथ्यपरक।", "Plain and factual."),
                ("'उद्योग बन्द हुने खतरा' व्यवसायीको भनाइ हो, तर शीर्षकमा तथ्यजस्तो देखाइएको छ।", "'Industry at risk of closing' is the operators' claim, presented as fact in the headline."),
            ],
            "sensitive": False,
            "sensitive_reason": "",
        },
        "owner_interest": True,
    },
]


def load_demo(conn) -> int:
    count = 0
    for i, story in enumerate(DEMO_STORIES):
        ts = now_iso()
        sid = conn.execute(
            "INSERT INTO stories (lang, created_at, updated_at, status, owner_interest, approved_by, approved_at)"
            " VALUES ('ne', ?, ?, 'published', ?, 'demo', ?)",
            (ts, ts, int(story["owner_interest"]), ts),
        ).lastrowid
        ids = []
        for j, (src, lang, title, excerpt) in enumerate(story["articles"]):
            ids.append(conn.execute(
                "INSERT OR IGNORE INTO articles (source_id, lang, url, title, excerpt, published_at, fetched_at, story_id)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (src, lang, f"https://example.org/demo/{i}/{j}", title, excerpt, ts, ts, sid),
            ).lastrowid)
        s = dict(story["summary"])
        s["headline_ratings"] = [
            {"article_id": aid, "score": score, "reason_ne": rne, "reason_en": ren}
            for aid, score, (rne, ren) in zip(ids, s.pop("ratings"), s.pop("reasons"))
        ]
        conn.execute("UPDATE stories SET summary_json=?, summarized_article_count=? WHERE id=?",
                     (json.dumps(s, ensure_ascii=False), len(ids), sid))
        count += 1
    conn.commit()
    return count
