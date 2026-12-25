"""Map Pipecat languages to the lip models of the MeshLite web SDK.

The face's lips are computed in the visitor's browser by a small speech model trained
for one language. The SDK has one model each for English, French and Mandarin Chinese;
any other language keeps the model of the avatar's own language (``"auto"``).
"""

from __future__ import annotations

import re
import unicodedata

from pipecat.transcriptions.language import Language

MESHLITE_LANGUAGES = ("en", "fr", "zh-CN")
"""Language codes the MeshLite web SDK has a lip model for."""

AUTO = "auto"
"""MeshLite code that keeps the lip model of the avatar's own language."""

# Chinese variants spoken in Mandarin. Cantonese (``yue``, ``zh-HK``) is not Mandarin.
_MANDARIN = {"zh", "zh-cn", "zh-tw", "zh-sg", "cmn", "cmn-hans", "cmn-hant", "zh-hans", "zh-hant"}


def to_meshlite_language(language: Language | str | None) -> str | None:
    """Return the MeshLite lip-model code for a Pipecat language.

    Args:
        language: A Pipecat :class:`~pipecat.transcriptions.language.Language`, a BCP-47
            string such as ``"en-US"``, or ``None``.

    Returns:
        ``"en"``, ``"fr"`` or ``"zh-CN"`` when MeshLite has a lip model for the language,
        ``"auto"`` for any other language, and ``None`` when ``language`` is ``None``
        or empty.

    Examples:
        >>> to_meshlite_language(Language.EN_GB)
        'en'
        >>> to_meshlite_language("fr-CA")
        'fr'
        >>> to_meshlite_language("es")
        'auto'
    """
    if language is None:
        return None
    code = str(language.value if isinstance(language, Language) else language).strip()
    if not code:
        return None
    lowered = code.lower().replace("_", "-")
    if lowered == AUTO:
        return AUTO
    primary = lowered.split("-", 1)[0]
    if primary == "en":
        return "en"
    if primary == "fr":
        return "fr"
    if lowered in _MANDARIN or (primary in {"zh", "cmn"} and lowered not in {"zh-hk", "zh-mo"}):
        return "zh-CN"
    return AUTO


# The language the bot really speaks, read from the words it says: Chinese when ideograms
# dominate, otherwise French or English from common words. Started from the MeshLite plugin
# for LiveKit Agents (languages.py). Words are written here without accents.
_FRENCH_WORDS = frozenset(
    """
    ai alors apres au aujourd'hui aussi aux avait avant avec avez avoir avons beaucoup
    besoin bien bienvenu bienvenue bienvenues bienvenus bonjour bonsoir c'est c'etait ce
    cela ces cet cette chez combien comme commencer commencons comment crois d'accord d'un
    d'une dans de demain demandez depuis des deux donc du elle elles en enchante enchantee
    enchantees enchantes encore est et etait ete etes etre faire fait faut fois heures ici
    il ils j'ai jamais je jour jours l'a l'ai l'appareil l'on la le les leur leurs lui m'a
    m'appelle ma mais maison meme merci mes moi moins mon n'a n'ai n'est n'y ne non nos
    notre nous ont ou oui par parler parlez pas personne peu peut peux plait plus pour
    pourquoi pouvez puis qu'elle qu'est qu'il quand que quel quelle quelles quelque
    quelques quels qui quoi rien s'est s'il sa sais salut sans se sera ses si soit sommes
    son sont souhaite sous souvent suis sur t'ecoute ta tes toi ton toujours tous tout
    toute toutes tres trois trop tu un une vais veut veux viens vient voici voila vos
    votre voudrais voulez vous y
    """.split()
)
_ENGLISH_WORDS = frozenset(
    """
    about an and are at be been but can could did do does don't for from get good got
    great had has have he hello help her here hi his how i i'm if in is it it's just know
    let let's like more much my need not now of okay one or our out please shall she
    should so some speak sure take tell than thank thanks that the their them then there
    these they this those to today up very want was we welcome well were what when where
    which who why will with would yes you your
    """.split()
)
# French or English words that other languages also write ("la", "que", "in", "was"): on
# their own they do not show that a text is French or English.
_SHARED_WORDS = frozenset(
    """
    ai an are be bien ces d'un de des do du en et had has he i il in is je la le les lui
    ma mais mes ne non nos of ou par que quel quelle qui sa se sera si so son sur sure ta
    toute tres tu un vos was we will y
    """.split()
)
# Common words of languages without a lip model that could pass for French or English.
_OTHER_WORDS = frozenset(
    """
    al alla amb anche ao aquest aquesta aqui auf bij che ciao com como con cu cual cuando
    da dal das dat dei del della delle dem den der deze di din dos e een ein eine el els
    em esta estan este eu foi fur gli gracias grazie ha hay hebben heeft het ho hola ich
    ik im isso ist kun kunt las lo los maar mas mi mit molto muy naar nao nel nicht niet o
    obrigado ola ons onze op os para pela pelo pentru per pero piu por puede puedes questa
    questo quiero sei ser seu seva sie sono su sua sunt sus tambem ti tiene um uma una und
    uw voce von voor wie wij wir zijn zu
    """.split()
)
_HAN = re.compile("[㐀-鿿]")
# Not the middle dot "・" (U+30FB): Chinese also writes it in foreign names.
_KANA = re.compile("[\u3040-\u30fa\u30fd-\u30ff]")
_ACCENTS = re.compile("[éèêàâùûçôîïë]", re.IGNORECASE)
# Letters and marks that neither French nor English uses ("ñ", "ß", "ã", "¿").
_OTHER_LETTERS = re.compile(r"[^\W\d_a-zàâæçéèêëîïôœùûüÿ]|[¿¡]", re.IGNORECASE)
_WORDS = re.compile("[a-z']+")


def spoken_language_of(text: str) -> str | None:
    """Return the lip-model code of the language a text is written in, if it is clear.

    Args:
        text: What the bot said in its current reply, so far.

    Returns:
        ``"zh-CN"``, ``"fr"`` or ``"en"``, or ``None`` when it is not sure: the text is too
        short (fewer than four telling words), mixed (no two-to-one majority), has no word
        that only French or only English uses, or looks like another language. A French or
        English name in a text of another language can still tip the answer.

    Examples:
        >>> spoken_language_of("Bonjour, je suis content de vous aider.")
        'fr'
        >>> spoken_language_of("Hello, I am happy to help you with this.")
        'en'
        >>> spoken_language_of("La entrega es gratis y el pedido llega de lunes a viernes.")
    """
    text = text.replace("\u2019", "'")
    if _KANA.search(text):
        return None  # Japanese, even when most of the text is Han characters
    han = len(_HAN.findall(text))
    letters = sum(1 for char in text if char.isalpha())
    if han >= 4 and han > letters * 0.3:
        return "zh-CN"
    french = len(_ACCENTS.findall(text)) * 0.5
    english = 0
    french_only = 0
    english_only = 0
    other = len(_OTHER_LETTERS.findall(text))
    plain = "".join(
        char
        for char in unicodedata.normalize("NFD", text.lower())
        if not unicodedata.combining(char)
    )
    for word in _WORDS.findall(plain):
        # Only French shortens "je" and "que" ("j'arrive", "qu'une").
        if word in _FRENCH_WORDS or word.startswith(("j'", "qu'")):
            french += 1
            french_only += word not in _SHARED_WORDS
        elif word in _ENGLISH_WORDS:
            english += 1
            english_only += word not in _SHARED_WORDS
        elif word in _OTHER_WORDS:
            other += 1
    if french + english < 4 or max(french, english) < 3 * other:
        return None
    if french >= 2 * english:
        return "fr" if french_only else None
    if english >= 2 * french:
        return "en" if english_only else None
    return None
