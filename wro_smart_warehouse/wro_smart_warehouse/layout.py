"""Random field layouts. The same mission and seed always give the same layout."""

import random

PRODUCTS = ['cylinder', 'cylinder', 'pyramid', 'pyramid', 'block', 'block']


def make_layout(mission, seed):
    """Return a plain dict that says what stands where. It contains no dimensions."""
    if mission not in (1, 2):
        raise ValueError('mission must be 1 or 2')
    if seed < 0:
        raise ValueError('seed must be 0 or larger')
    rng = random.Random(seed)

    layout = {
        'mission': mission,
        'seed': seed,
        'start_station': rng.choice(['left', 'right']),
        # Both cone spots of a blocked corridor are used.
        'blocked_corridors': rng.choice([[1, 3], [2, 4]]),
        'shelf_boxes': [],    # bay numbers that hold an empty box
        'cards': {},          # order area -> number of dots (mission 1)
        'bench_products': [],  # product in each bench box, left to right (mission 2)
    }

    if mission == 1:
        layout['shelf_boxes'] = list(range(1, 10))
        numbers = rng.sample(range(1, 10), 5)
        layout['cards'] = {area: n for area, n in enumerate(numbers, start=1)}
    else:
        layout['shelf_boxes'] = [rng.choice(row) for row in ([1, 2, 3], [4, 5, 6], [7, 8, 9])]
        layout['bench_products'] = rng.sample(PRODUCTS, 4)
    return layout
