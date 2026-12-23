"""Regenerate the MAG-GRAV joint enclosure and GTC measurement policy."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from omega import joint_diamond
from omega.bench_joint_diamond import check


def main():
    report = json.loads(Path(joint_diamond.__file__).with_name('joint_diamond_results.json').read_text())
    with ProcessPoolExecutor(4) as pool:
        result = joint_diamond.design(report['receipt'], mapper=pool.map)
    if json.loads(json.dumps(result)) != report['design']:
        raise ArithmeticError('regenerated measurement policy differs')
    ref = check(report['receipt'])
    if ref['samples'] != report['reference']['samples'] or result['physical_success'] is not False:
        raise ArithmeticError('invalid numerical reference or physical claim')
    print(json.dumps(dict(worlds=result['worlds'], reference=ref, physical_success=False)))


if __name__ == '__main__':
    main()
