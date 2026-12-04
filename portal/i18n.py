"""Interface text in Nepali and English. Have a native editor review the Nepali before launch."""

STRINGS = {
    "tagline": {"ne": "के भयो, कसले कसरी लेख्यो — स्रोतसहित।", "en": "What happened, and how each outlet covered it — with sources."},
    "home": {"ne": "गृहपृष्ठ", "en": "Home"},
    "submit_issue": {"ne": "विषय पठाउनुहोस्", "en": "Submit an issue"},
    "standards": {"ne": "हाम्रो बडापत्र", "en": "Our standards"},
    "corrections": {"ne": "सच्याइ", "en": "Corrections"},
    "other_lang": {"ne": "English", "en": "नेपाली"},
    "outlets_covered": {"ne": "माध्यमले लेखे", "en": "outlets covered this"},
    "how_covered": {"ne": "कसले कसरी लेख्यो", "en": "How each outlet covered it"},
    "original_headline": {"ne": "मूल शीर्षक", "en": "Original headline"},
    "plain_headline": {"ne": "सीधा शीर्षक", "en": "Plain headline"},
    "clickbait_vs_plain": {"ne": "उत्तेजक शीर्षक बनाम सीधा तथ्य", "en": "Clickbait vs. plain facts"},
    "sensationalism": {"ne": "उत्तेजकता", "en": "Sensationalism"},
    "established": {"ne": "पुष्टि", "en": "Established"},
    "claim": {"ne": "दाबी", "en": "Claim"},
    "reported_by": {"ne": "स्रोत", "en": "Reported by"},
    "disagreements": {"ne": "माध्यमहरूबीच फरक", "en": "Where outlets disagree"},
    "read_original": {"ne": "मूल समाचार पढ्नुहोस्", "en": "Read original"},
    "machine_note": {
        "ne": "यो सारांश सफ्टवेयरले माथिका स्रोतबाट तयार गरेको हो र सम्पादकले स्वीकृत गरेका हुन्। हामी आफैं नयाँ तथ्य थप्दैनौं।",
        "en": "This summary was drafted by software from the sources above and approved by an editor. We add no facts of our own.",
    },
    "owner_disclosure": {
        "ne": "खुलासा: यस पोर्टलका सञ्चालकहरूको यस क्षेत्रमा व्यावसायिक स्वार्थ छ। यो समाचार हाम्रो सम्पादकीय बडापत्रअनुसार स्वतन्त्र रूपमा सम्पादन गरिएको हो।",
        "en": "Disclosure: this portal's owners have business interests in this sector. This story was edited independently under our Editorial Charter.",
    },
    "no_stories": {"ne": "अहिले प्रकाशित समाचार छैन।", "en": "No published stories yet."},
    "approved_by": {"ne": "स्वीकृत", "en": "Approved by"},
    "submit_intro": {
        "ne": "ठूला माध्यमले बेवास्ता गरेको विषय छ? प्रमाणसहित पठाउनुहोस्। हामी पुष्टि गरेर अर्को पक्षसँग पनि बुझेर मात्र प्रकाशित गर्छौं। हामी समाचारका लागि कहिल्यै पैसा लिँदैनौं।",
        "en": "Is an issue being ignored by the big outlets? Send it with evidence. We verify it and contact the other side before publishing. We never take money for coverage.",
    },
    "f_name": {"ne": "नाम (ऐच्छिक)", "en": "Name (optional)"},
    "f_contact": {"ne": "फोन वा इमेल (पुष्टिका लागि)", "en": "Phone or email (so we can verify)"},
    "f_title": {"ne": "विषय", "en": "Subject"},
    "f_body": {"ne": "के भयो? कहाँ? कहिले? को संलग्न छन्?", "en": "What happened? Where? When? Who is involved?"},
    "f_evidence": {"ne": "प्रमाण (कागजात, फोटो वा लिंक)", "en": "Evidence (document, photo or links)"},
    "f_send": {"ne": "पठाउनुहोस्", "en": "Send"},
    "thanks": {"ne": "धन्यवाद। सम्पादकले तपाईंको सूचना हेर्नुहुनेछ।", "en": "Thank you. An editor will review your submission."},
    "required": {"ne": "विषय र विवरण आवश्यक छ।", "en": "Subject and details are required."},
    "our_sources": {"ne": "हाम्रा स्रोत", "en": "Our sources"},
    "sources_intro": {
        "ne": "हामी यी माध्यमका शीर्षक र लिंक सङ्कलन गर्छौं। राजनीतिक झुकावको दायरा समेट्न यिनीहरू छानिएका हुन्, आकारका आधारमा होइन। पूरा समाचार पढ्न सधैं मूल माध्यममा जानुहोस्।",
        "en": "We collect headlines and links from these outlets. They are chosen to cover a range of political leanings, not by size. Always read the full story on the original outlet.",
    },
    "language": {"ne": "भाषा", "en": "Language"},
    "lang_ne": {"ne": "नेपाली", "en": "Nepali"},
    "lang_en": {"ne": "अंग्रेजी", "en": "English"},
    "rate_limited": {"ne": "धेरै पटक पठाइयो। एक घण्टापछि फेरि प्रयास गर्नुहोस्।", "en": "Too many submissions. Please try again in an hour."},
    "never_pay": {"ne": "हामी समाचार छाप्न कहिल्यै पैसा लिँदैनौं।", "en": "We never take money for coverage."},
    "contact": {"ne": "सम्पर्क", "en": "Contact"},
    "not_found": {"ne": "यो पृष्ठ भेटिएन।", "en": "Page not found."},
    "privacy_note": {
        "ne": "तपाईंको IP ठेगाना हामी भण्डारण गर्दैनौं। सम्पर्क विवरण सम्पादकले मात्र देख्छन्।",
        "en": "We do not store your IP address. Contact details are seen only by editors.",
    },
    "no_corrections": {"ne": "अहिलेसम्म कुनै सच्याइ छैन।", "en": "No corrections yet."},
}


def make_t(lang: str):
    def t(key: str) -> str:
        return STRINGS[key][lang]
    return t
