"""RCA experimental: bounded local cycle accounting, not host interception."""
class Governor:
    def __init__(self, limit=3):
        if type(limit) is not int or not 0 <= limit <= 10:
            raise ValueError('limit must be integer 0..10')
        self.limit=limit
        self.spent=0
        self.pending=None
        self.stagnant=0
        self.best=None
        self.seen=set()
        self.stop=None
    def reserve(self, issue, depth=0):
        if self.stop or self.pending is not None or self.spent>=self.limit:
            raise RuntimeError('cycle unavailable')
        if not isinstance(issue,str) or not issue.strip() or issue in self.seen or type(depth) is not int or not 0<=depth<=2:
            raise ValueError('invalid or duplicate issue')
        self.spent+=1
        self.seen.add(issue)
        self.pending=self.spent
        return self.pending
    def finish(self, ticket, candidate, score, verifier):
        if self.pending is None or ticket!=self.pending:
            raise RuntimeError('invalid ticket')
        verified=verifier(candidate,score) is True
        improved=verified and (self.best is None or score>self.best[0])
        if improved:
            self.best=(score,candidate)
        self.stagnant=0 if improved else self.stagnant+1
        self.pending=None
        if self.stagnant>=2: self.stop='NO_PROGRESS'
        elif self.spent>=self.limit: self.stop='LIMIT'
        return improved
    def cancel(self):
        self.stop='CANCELLED'
