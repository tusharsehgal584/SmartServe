def normalize(values, invert=False):
    """Normalize a list of values to 0-1 range. invert=True for lower-is-better."""
    mn, mx = min(values), max(values)
    if mx == mn:
        return [1.0] * len(values)
    normed = [(v - mn) / (mx - mn) for v in values]
    return [1 - n if invert else n for n in normed]


def get_weights(urgency):
    """Return dynamic weights based on urgency (1-5)."""
    if urgency <= 2:     # Low urgency: care more about price & rating
        return {
            'rating'       : 0.35,
            'price'        : 0.30,
            'response_time': 0.10,
            'distance'     : 0.15,
            'experience'   : 0.10
        }
    elif urgency == 3:   # Medium: balanced
        return {
            'rating'       : 0.25,
            'price'        : 0.25,
            'response_time': 0.20,
            'distance'     : 0.20,
            'experience'   : 0.10
        }
    else:                # High urgency: response time dominates
        return {
            'rating'       : 0.20,
            'price'        : 0.10,
            'response_time': 0.40,
            'distance'     : 0.25,
            'experience'   : 0.05
        }


def score_and_rank(providers, urgency, max_budget, user_district):
    """
    Main scoring function.
    Returns providers sorted by composite score (highest first).
    Each provider dict gets a 'score' and 'score_breakdown' added.
    """
    weights = get_weights(urgency)

    # Extract raw values for normalization
    ratings  = [p['rating']           for p in providers]
    prices   = [p['price_per_hour']   for p in providers]
    times    = [p['response_time_min'] for p in providers]
    dists    = [p['distance_km']       for p in providers]
    exps     = [p['experience_years']  for p in providers]

    # Normalize all factors
    n_rating  = normalize(ratings)
    n_price   = normalize(prices,  invert=True)
    n_time    = normalize(times,   invert=True)
    n_dist    = normalize(dists,   invert=True)
    n_exp     = normalize(exps)

    # District match bonus (+0.05 if same district)
    district_bonus = [
        0.05 if p['district'].lower() == user_district.lower() else 0
        for p in providers
    ]

    scored = []
    for i, p in enumerate(providers):
        composite = (
            weights['rating']        * n_rating[i] +
            weights['price']         * n_price[i]  +
            weights['response_time'] * n_time[i]   +
            weights['distance']      * n_dist[i]   +
            weights['experience']    * n_exp[i]    +
            district_bonus[i]
        )
        provider_copy = dict(p)
        provider_copy['score'] = round(min(composite, 1.0) * 100, 1)
        provider_copy['score_breakdown'] = {
            'rating_score'  : round(n_rating[i]  * 100, 1),
            'price_score'   : round(n_price[i]   * 100, 1),
            'response_score': round(n_time[i]    * 100, 1),
            'distance_score': round(n_dist[i]    * 100, 1),
            'exp_score'     : round(n_exp[i]     * 100, 1)
        }
        scored.append(provider_copy)

    scored.sort(key=lambda x: x['score'], reverse=True)
    return scored