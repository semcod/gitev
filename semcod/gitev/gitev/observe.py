"""Read-only, allowlisted projections of actual typed advisor exchanges."""
import json
from uuid import uuid4
from .advisor import STRATEGIES, ABSTAIN

class ObservedAdvisor:
    def __init__(self, backend, events):
        self.backend = backend
        self.events = events

    def decide_choice_questions(self, context, payload):
        call = uuid4().hex[:12]
        # Never forward raw context, prompts, tokens or exception messages.
        questions = []
        allowed = set(STRATEGIES + ABSTAIN + ('true','false','0','1','2','3','4'))
        for q in payload['questions']:
            if q['id'] in ('strategy','proceed','risk'):
                questions.append({'id':q['id'], 'options':[v for v in q['options'] if v in allowed]})
        self.events.emit('models', f'{call} D1 REQUEST '+json.dumps(questions))
        try:
            result = self.backend.decide_choice_questions(context, payload)
        except Exception:
            self.events.emit('models', f'{call} D1 ERROR (details withheld)')
            raise
        answers = result.get('answers', {}) if isinstance(result,dict) else {}
        safe = {k:v for k,v in answers.items() if k in ('strategy','proceed','risk') and isinstance(v,str) and v in allowed} if isinstance(answers,dict) else {}
        self.events.emit('models', f'{call} D1 RESPONSE '+json.dumps(safe))
        return result

def observed_advise(records, problem, environment, advisor, context, events):
    from .advisor import advise
    result = advise(records, problem, environment, ObservedAdvisor(advisor,events), context)
    events.emit('policy', 'Local advisor gate: '+('ADVISORY' if result['status']=='advisory' else 'BLOCKED'))
    events.emit('policy', 'Native Policy DSL: NOT EVALUATED; execution authority: NOT GRANTED')
    return result
