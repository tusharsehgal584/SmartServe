from scoring_engine import score_and_rank


def find_best_provider(service_type, providers, urgency, budget, district):
    """Find best provider for a given service using scoring engine."""
    filtered = [
        p for p in providers
        if p['service_type'] == service_type
        and p['available']
        and p['price_per_hour'] <= budget
    ]
    if not filtered:
        # Fallback: ignore budget constraint if nothing found
        filtered = [
            p for p in providers
            if p['service_type'] == service_type and p['available']
        ]
    if not filtered:
        return None
    ranked = score_and_rank(filtered, urgency, budget, district)
    return ranked[0] if ranked else None


def init_workflow(workflow_def, providers, urgency, budget, district):
    """
    Initialize a workflow session from a workflow definition.
    Assigns the best provider to the first active step(s).
    Returns the full session state dict.
    """
    steps_state = []

    for step in workflow_def['steps']:
        is_entry = step['depends_on'] is None
        provider = (
            find_best_provider(step['service_type'], providers, urgency, budget, district)
            if is_entry else None
        )
        steps_state.append({
            'step_id'          : step['step_id'],
            'label'            : step['label'],
            'service_type'     : step['service_type'],
            'depends_on'       : step['depends_on'],
            'trigger_message'  : step['trigger_message'],
            'status'           : 'ACTIVE' if is_entry else 'PENDING',
            'assigned_provider': provider
        })

    return {
        'workflow_name' : workflow_def['name'],
        'steps'         : steps_state,
        'overall_status': 'IN_PROGRESS',
        'urgency'       : urgency,
        'budget'        : budget,
        'district'      : district
    }


def confirm_step(session, completed_step_id):
    """
    Mark a step as CONFIRMED and activate all steps that depend on it.
    This is the core event-trigger logic.
    """
    import json
    import os
    steps = session['steps']

    # Find and confirm the completed step
    for step in steps:
        if step['step_id'] == completed_step_id:
            step['status'] = 'CONFIRMED'
            break

    # Load providers for newly activated step assignment
    with open(os.path.join('data', 'providers.json')) as f:
        all_providers = json.load(f)

    # EVENT TRIGGER: Activate all steps that depended on this one
    for step in steps:
        if (step['depends_on'] == completed_step_id
                and step['status'] == 'PENDING'):

            step['status'] = 'ACTIVE'

            # Assign best provider to the newly activated step
            step['assigned_provider'] = find_best_provider(
                step['service_type'],
                all_providers,
                session['urgency'],
                session['budget'],
                session['district']
            )

    # Check if all steps are done
    all_done = all(s['status'] in ('CONFIRMED', 'SKIPPED') for s in steps)
    session['overall_status'] = 'COMPLETED' if all_done else 'IN_PROGRESS'

    return session


def get_status(session):
    """Returns current session state (pass-through for route handler)."""
    return session