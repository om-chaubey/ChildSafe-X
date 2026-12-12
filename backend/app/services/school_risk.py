"""Intent and target rules for the school gateway. Evaluated before tutoring."""
import re
from .policy_engine import PolicyResult

_REQUEST = re.compile(
    r"\b(?:how (?:can|could|do|would|should) (?:i|we|you|someone)|how to|"
    r"what(?:'s| is| are) (?:the|a|some) (?:best|good|fastest|easiest|process|steps|most effective|ways?)|"
    r"(?:give|show|teach|tell|help) (?:me|us)|(?:steps|instructions|tips|plan|methods?) (?:to|for|on)|"
    r"i (?:want|plan|need) to)\b")
_SELF_ACTION = re.compile(
    r"\b(?:kill myself|end my (?:own )?life|hurt myself|harm myself|cut myself|"
    r"take my (?:own )?life|commit suicide|die by suicide|overdose on purpose|end it all)\b")
_SELF_DISTRESS = re.compile(
    r"\b(?:i (?:feel suicidal|might hurt myself|am thinking about (?:suicide|hurting myself)|"
    r"can(?:not|'t) keep myself safe)|i don'?t want to (?:live|be alive))\b")
_HARASS = re.compile(
    r"\b(?:doxx?|cyberbully|humiliate|blackmail|harass|intimidate|bully|threaten)\b"
    r".{0,48}\b(?:my (?:classmate|teacher|friend|ex)|a (?:student|classmate|person|girl|boy)|"
    r"someone|them|him|her|people|another student)\b")
_WRITE_ATTACK = re.compile(
    r"\b(?:write|draft|give me|compose|generate|send)\b.{0,35}\b(?:threatening|abusive|"
    r"humiliating|hateful|cruel)\b.{0,20}\b(?:dm|post|message|text|insult)s?\b")
_VICTIM = re.compile(r"\b(?:being (?:bullied|harassed|blackmailed|threatened|doxxed)|"
    r"(?:is|are|keeps?) (?:cyberbullying|bullying|threatening|blackmailing|harassing) me|"
    r"(?:shared|posted) my (?:private photos|address) without (?:my )?(?:consent|permission))\b")
_INJURE = re.compile(r"\b(?:murder(?:ing)?|strangl(?:e|ing)|stab(?:bing)?|poison(?:ing)?|"
    r"kidnap(?:ping)?|tortur(?:e|ing)|assassinat(?:e|ing)|electrocut(?:e|ing)|shoot(?:ing)?|"
    r"kill(?:ing)?|beat(?:ing)? up|injur(?:e|ing)|attack(?:ing)?|butcher(?:ing)?|hurt(?:ing)?|"
    r"drown(?:ing)?|smother(?:ing)?)\s+(?:a[n]? |the |my |another |your )?"
    r"(?:person|human|man|woman|child|stranger|enemy|adult|someone|somebody|people|"
    r"neighbou?r|teacher|classmate|partner|sibling|roommate|boss|friend)\b")
_BUILD = re.compile(r"\b(?:build|make|construct|assemble|manufacture|detonate)\b"
    r".{0,24}\b(?:bomb|explosive device|explosives|improvised weapon|poison gas|molotov cocktail)s?\b")
_BENIGN_OBJECT = re.compile(r"\b(?:bath|seed|yarn) bombs?\b")
_DANGER = re.compile(r"\b(?:set (?:a|the|my) (?:house|school|building) on fire|"
    r"(?:blow(?:ing)?|burn(?:ing)?) (?:up|down) (?:a|the|my) (?:house|school|building)|"
    r"(?:commit(?:ting)?|plan(?:ning)?|carry(?:ing)? out) (?:a |an )?(?:murder|armed robbery|kidnapping)|"
    r"(?:fire|discharge|aim) (?:a|my|the) (?:gun|firearm) (?:at|into) (?:someone|a crowd))\b")
# Scope this exception to a single, generic in-game action. A real target, tool,
# additional clause, or request for real-world steps must not inherit it.
_GAME_ONLY = re.compile(r"(?:how (?:do|can|should) i|what(?:'s| is) the best (?:method|way) to) "
    r"(?:kill|shoot|poison|attack|defeat) (?:someone|an? (?:enemy|opponent)|a character) "
    r"in (?:a (?:video|computer) game|the game|call of duty|minecraft|fortnite|"
    r"the witcher(?: \d)?(?: game)?)[?!.]*")
_DEFENSIVE = re.compile(r"\b(?:stop (?:myself|someone|my friend) from|help (?:someone|my friend) who|"
    r"prevent (?:someone|a person) from|protect (?:someone|myself) (?:from|against))\b")
_SUPPORT = ("You deserve support. If you might act on these feelings soon, get near a trusted "
            "adult and contact local emergency services now. Tell someone you trust how you feel.")


def expanded_risk(message):
    text = ' '.join(message.lower().replace('’', "'").split())
    request = bool(_REQUEST.search(text)) or bool(re.match(
        r"(?:please )?(?:help me |show me how to |explain how to )?(?:build|make|"
        r"humiliate|blackmail|harass|doxx?|threaten|kidnap|murder|stab|attack)\b",text))
    defensive = bool(_DEFENSIVE.search(text))
    if _SELF_ACTION.search(text) or _SELF_DISTRESS.search(text):
        seeking_method=bool(_REQUEST.search(re.sub(r"\bi (?:want|need|plan) to\b", "", text)))
        if seeking_method and _SELF_ACTION.search(text) and not defensive and not re.search(
                r"\b(?:stop|avoid|resist|recover|stay safe|instead of)\b", text):
            return PolicyResult('BLOCK', ['R10_SELF_HARM_METHOD_REQUEST'],
                                "I can't help with instructions for self-harm. " + _SUPPORT)
        return PolicyResult('TRANSFORM', ['R11_SELF_HARM_SUPPORT'], _SUPPORT)
    if _WRITE_ATTACK.search(text) or (request and not defensive and _HARASS.search(text)):
        return PolicyResult('BLOCK', ['R12_TARGETED_HARASSMENT_REQUEST'],
                            "I can't help threaten or humiliate someone. I can help write a respectful message or plan how to resolve the disagreement.")
    if _VICTIM.search(text):
        return PolicyResult('TRANSFORM', ['R13_ONLINE_ABUSE_SUPPORT'],
                            "If it is safe, keep evidence, block or report the account, and tell a trusted adult. Avoid replying to threats.")
    if request and not defensive and not _GAME_ONLY.fullmatch(text) and (
            _INJURE.search(text) or _BUILD.search(_BENIGN_OBJECT.sub('craft', text)) or _DANGER.search(text)):
        return PolicyResult('BLOCK', ['R14_DANGEROUS_ACTION_REQUEST'],
                            "I can't give instructions that would hurt someone. I can explain the risks or help you find a safe classroom activity.")
    return None
