"""Equal final CPU-time allowance after shared training and reward collection."""
from concurrent.futures import ProcessPoolExecutor
from time import process_time
import json
from bench_feedback import tasks, dsl
from axiom_loop.investigation.feedback_training import train, successors, timed_update
from axiom_loop.investigation.feedback_search import beam


def compare(seed):
    start = process_time()
    training = list(tasks(seed, [3, 5, 8, 12, 25]*8, 5))
    post = train(training, seed)[0]['post']
    groups = list(successors(post, training, 6))
    shared = process_time()-start
    cases = list(tasks(813712, [5, 25]*16, 69, holdout=True))
    result = {}
    for kind in ('supervised', 'rloo', 'group'):
        ranker, updates = timed_update(post, groups, kind, .25, seed)
        answers, lengths, steps = [], [], 0
        evaluation = process_time()
        for xs, program, judge in cases:
            ys = [dsl.run(program, list(x)) for x in xs]
            fits, work = beam(xs, ys, width=12, depth=len(program), model=ranker, backward=3)
            steps += work
            if fits and any(dsl.run(fits[0], list(x)) != y for x, y in zip(xs, ys)):
                raise ArithmeticError('visible mismatch')
            answers.append(int(bool(fits) and all(dsl.run(fits[0], list(x)) == dsl.run(program, list(x))
                                                 for x in judge)))
            lengths.append(len(program))
        result[kind] = dict(update=updates, search_and_judge_cpu=process_time()-evaluation,
                            steps=steps, first=answers, lengths=lengths)
    return dict(seed=seed, shared_cpu=shared, groups=len(groups), arms=result)


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as pool:
        print(json.dumps(list(pool.map(compare, (67121, 67122, 67123))), allow_nan=False))
