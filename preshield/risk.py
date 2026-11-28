def fuse(decoded, permissions, simulation, static, historical, ml=None):
    reasons = []
    reliability = 'not_evaluated'
    decision = 'UNKNOWN'
    maliciousness = 'unknown'

    if simulation.get('status') == 'success':
        reliability = 'single_snapshot'

    # ------------------------------------------------------------
    # 1. Unexpected asset effects
    # ------------------------------------------------------------
    if simulation.get('unexpected_effects'):
        decision = 'WARNING'
        reasons.append({
            'kind': 'intent_effect_mismatch',
            'text': (
                'The simulation found asset movement beyond the amount '
                'the request said it should use.'
            ),
            'evidence': simulation['unexpected_effects']
        })

    # ------------------------------------------------------------
    # 2. Explicit permission exposure
    # ------------------------------------------------------------
    high_permissions = [
        p for p in permissions
        if p.get('severity') == 'high_exposure'
    ]

    if high_permissions:
        decision = 'WARNING'

        for p in high_permissions:
            kind = p.get('kind')

            if kind == 'erc20_permission':
                if p.get('unlimited'):
                    text = (
                        'This transaction asks an address to spend an '
                        'unlimited amount of your tokens.'
                    )
                else:
                    text = (
                        'This transaction gives another address permission '
                        'to spend your tokens.'
                    )

            elif kind == 'operator_permission':
                text = (
                    'This transaction gives another address permission to '
                    'manage all NFTs in this collection.'
                )

            else:
                text = (
                    'This transaction requests a broad permission that '
                    'could affect your assets.'
                )

            reasons.append({
                'kind': 'permission_exposure',
                'text': text,
                'evidence': p
            })

    # ------------------------------------------------------------
    # 3. Simulation divergence
    # ------------------------------------------------------------
    if simulation.get('feasible_divergence'):
        reliability = 'witnessed_divergence'
        decision = 'WARNING'

        reasons.append({
            'kind': 'simulation_divergence',
            'text': (
                'The same request produced different results after a '
                'documented state change. This means the result can depend '
                'on contract state.'
            ),
            'evidence': simulation['feasible_divergence']
        })

    # ------------------------------------------------------------
    # 4. Static state dependence
    # ------------------------------------------------------------
    if static.get('candidate') and reliability == 'single_snapshot':
        reliability = 'unassessed_state_dependency'

        reasons.append({
            'kind': 'static_candidate',
            'text': (
                'The contract contains state-dependent branches. '
                'The analyzer cannot prove that this request is affected '
                'by those branches.'
            )
        })

    # ------------------------------------------------------------
    # 5. DELEGATECALL
    #
    # This is important for the UI because delegatecall means the code
    # executed for the call can come from another implementation/context.
    # It is not automatically malicious, but it deserves review.
    # ------------------------------------------------------------
    if static.get('delegatecall'):
        if decision == 'UNKNOWN':
            decision = 'WARNING'

        reasons.append({
            'kind': 'delegatecall',
            'text': (
                'The contract uses DELEGATECALL. Part of the behavior '
                'can come from another contract, so the visible target '
                'code may not fully describe what will execute.'
            )
        })

    # ------------------------------------------------------------
    # 6. Historical evidence
    # ------------------------------------------------------------
    labels = [
        r for r in historical.get('records', [])
        if r.get('label') == 'malicious'
    ]

    if labels:
        decision = 'WARNING'

        reasons.append({
            'kind': 'historical_label',
            'text': (
                'This address has a validated historical security label '
                'available at the analysis cutoff. This is supporting '
                'evidence and does not prove that this particular '
                'transaction is malicious.'
            ),
            'evidence': labels
        })

    # ------------------------------------------------------------
    # 7. ML IS SUPPORTING CONTRACT EVIDENCE ONLY
    #
    # IMPORTANT:
    # A high bytecode score must NOT by itself turn a transaction into
    # WARNING. The model classifies contract bytecode, not transaction
    # intent or transaction-level fund theft.
    # ------------------------------------------------------------
    model_evidence = []

    for contract in (ml or {}).get('contracts', []):
        if contract.get('status') == 'scored':
            model_evidence.append({
                'address': contract.get('address'),
                'role': contract.get('role'),
                'score': contract.get('score'),
                'threshold': contract.get('threshold'),
                'alert': contract.get('alert'),
                'model_id': contract.get('model_id')
            })

    # Store ML evidence without converting it into a transaction warning.
    # This is intentionally separate from `reasons`.
    # The UI can display it as "Contract model evidence".
    # ------------------------------------------------------------

    # ------------------------------------------------------------
    # 8. No observed warning
    #
    # If simulation succeeded and no dangerous permission/effect/static
    # signal exists, allow the UI to present the result as "No observed
    # warning", even if the transaction function itself could not be
    # completely decoded.
    #
    # Unknown semantics are still reported separately by the UI.
    # ------------------------------------------------------------
    dangerous_permission = any(
        p.get('severity') in ['high_exposure']
        for p in permissions
    )

    dangerous_effects = bool(simulation.get('unexpected_effects'))
    dangerous_static = bool(static.get('delegatecall'))

    if (
        decision == 'UNKNOWN'
        and simulation.get('status') == 'success'
        and not dangerous_permission
        and not dangerous_effects
        and not dangerous_static
    ):
        decision = 'NO_OBSERVED_WARNING'

    return {
        'decision': decision,
        'maliciousness': maliciousness,
        'simulation_reliability': reliability,
        'reasons': reasons,
        'model_evidence': model_evidence,

        'policy': (
            'deterministic-v0.3; transaction warnings are based on '
            'permissions, simulated effects, state/delegation evidence '
            'and validated historical evidence. Contract ML is supporting '
            'bytecode evidence and is not a transaction probability.'
        ),

        'notice': (
            'No observed warning does not guarantee that a contract is safe. '
            'Some contract behavior and unmonitored assets may remain unknown.'
        )
    }
