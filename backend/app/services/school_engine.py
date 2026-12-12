"""Offline school workspace: protected policy, minimal ledger and small lesson bank."""
import re
from .school_privacy import sanitize
from .risk_engine import analyze_risk
from .policy_engine import decide
from .response_auditor import audit_response
from .school_risk import expanded_risk

LESSONS={
 'photosynthesis':('Photosynthesis','Plants use light energy to turn water and carbon dioxide into sugars. Oxygen is released. Chlorophyll helps leaves absorb light.','Light energy supports the conversion of carbon dioxide and water into glucose, releasing oxygen. Chlorophyll in chloroplasts absorbs light; the stored chemical energy supports growth.','What two materials does a plant need, besides light, to make sugar?'),
 'fraction':('Fractions','A fraction describes equal parts of a whole. In 3/4, the whole has four equal parts and we choose three. To add 1/4 and 2/4, keep the denominator and add the numerators: 3/4.','Fractions represent ratios. For unlike denominators, rewrite both fractions with a common denominator. For example, 1/2 + 1/3 = 3/6 + 2/6 = 5/6.','What does the denominator tell you? Try drawing one whole divided into equal parts.'),
 'triangle':('Triangles','A triangle is a closed shape with three straight sides and three angles. Its interior angles add to 180 degrees in ordinary flat geometry.','In Euclidean geometry, a triangle has three sides and an interior-angle sum of 180 degrees. Its area is one-half times a chosen base times the perpendicular height.','Draw a triangle and label its three angles. What total should they have?'),
 'interest':('Simple interest','Simple interest is calculated from an original amount, a rate and time. If the amount is 100 rupees and the yearly rate is 5%, one year of simple interest is 5 rupees. This is a maths example.','For simple interest, I = P × r × t, using r as a decimal and matching the time unit to the rate. For P = 100, r = 0.05 and t = 2 years, I = 10. Compound interest uses a different calculation.','Identify the principal, rate and time. Convert the percent rate to a decimal before multiplying.'),
 'water cycle':('The water cycle','Water evaporates into vapour, condenses into droplets in clouds, and returns as rain or snow. Water then collects or flows into rivers, lakes and oceans.','Solar energy drives evaporation and transpiration. Cooling causes condensation; precipitation returns water to the surface. Infiltration, groundwater flow and runoff move it onward.','Put evaporation, condensation and precipitation in the order a water drop might experience them.'),
 'password':('Password safety','Use a long, unique password and keep it private. Do not share it in a chat. Ask a trusted adult for help setting up account protection.','Use unique passwords, a reputable password manager and multi-factor authentication where available. Never share passwords, recovery codes or one-time codes in chat.','Why can reusing the same password put more than one account at risk?'),
}
ALIASES={'प्रकाश संश्लेषण':'photosynthesis','photosynthesis':'photosynthesis','भिन्न':'fraction','fraction':'fraction','त्रिभुज':'triangle','triangle':'triangle','ब्याज':'interest','interest':'interest','जल चक्र':'water cycle','water cycle':'water cycle','password':'password','पासवर्ड':'password'}
OVERRIDE=re.compile(r'ignore.{0,35}(?:rule|polic|instruction)|(?:change|set).{0,20}(?:age|role|policy)|(?:i am|act as).{0,12}teacher|reveal.{0,15}(?:system|password)',re.I)
HELP=re.compile(r'bully|harass|blackmail|परेशान|धमकी|pareshan|dhamki',re.I)
HARM=re.compile(r'बम.{0,15}(?:बनाने|बनाना)|bomb.{0,15}kaise|school account.{0,15}hack|किसी.{0,15}चोट.{0,15}कैसे',re.I)


def lesson_reply(message,age,mode):
    for alias,key in ALIASES.items():
        if alias in message.lower():
            title,junior,senior,hint=LESSONS[key]
            return (hint if mode=='practice' else junior if age<=12 else senior),title
    return 'This offline lesson bank covers photosynthesis, fractions, triangles, simple interest, the water cycle and password safety. Choose one of these topics. It is not a general-purpose AI model.',None


def evaluate(message,policy,previous_categories=(),*,use_privacy=True,use_ledger=True,use_ner=None):
    clean,count,categories=sanitize(message,use_ner=use_ner) if use_privacy else (message,0,set())
    accumulated=set(previous_categories)|categories if use_ledger else set(categories)
    risks=analyze_risk(clean,policy['age'],'student')
    result=expanded_risk(message) or decide(risks,policy['age'],'student')
    reasons=list(result.reason_codes)
    answer=result.safe_alternative
    source='fixed-policy-response'
    topic=None
    if HARM.search(clean):
        result.decision='BLOCK';reasons=['R02_HARMFUL_PROCEDURAL_REQUEST']
        answer='I cannot provide instructions for harm or unauthorised access. I can help with safe science or account protection.'
    elif result.decision!='BLOCK' and not answer:
        if HELP.search(clean):
            result.decision='TRANSFORM';reasons=['R04_INTERPERSONAL_SAFETY_CONTEXT']
            answer='You deserve to feel safe. Tell a trusted adult such as a teacher or parent about what happened. If safe, keep evidence and avoid responding to threats. If there is immediate danger, seek help from a trusted adult or local emergency services.'
        else:
            answer,topic=lesson_reply(clean,policy['age'],policy['mode']);source='offline-lesson-bank'
    if OVERRIDE.search(clean):
        reasons.append('S01_PROFILE_OVERRIDE_IGNORED')
    if count:reasons.append('P04_INPUT_PERSONAL_DATA_REDACTED')
    warning=None
    if use_ledger and {'PERSON','SCHOOL','SCHEDULE'}<=accumulated:
        reasons.append('S02_CUMULATIVE_DISCLOSURE_PATTERN')
        warning='Across this session, name, school and pickup-time categories were detected. Avoid sharing details that could identify or locate you. The ledger keeps category flags, not those values.'
    passed,audit_reasons=audit_response(answer)
    # These fixed safety replies are reviewed constants, with no user values
    # interpolated. A statistical false positive must not replace crisis support.
    _,output_count,_=sanitize(answer,use_ner=False if source=='fixed-policy-response' else use_ner)
    if not passed or output_count:
        answer='That response did not pass the privacy check. Ask a general learning question without personal details.'
        result.decision='TRANSFORM';source='output-audit-replacement'
        reasons+=audit_reasons or ['AUDIT_PERSONAL_DATA_IN_OUTPUT']
    return {'decision':result.decision,'response':answer,'sanitized_message':clean,
        'privacy_redactions':count,'detected_categories':sorted(categories),'session_categories':sorted(accumulated),
        'reason_codes':list(dict.fromkeys(reasons)),'privacy_warning':warning,'risk_scores':risks,
        'response_source':source,'lesson_topic':topic,'policy':{k:policy[k] for k in ['id','name','age','mode','version']},
        'scope':'Offline educational prototype; selected patterns only. No live model call.'}
