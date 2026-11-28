"""Contract sweep: run a library of common dangerous calldata patterns against a target
contract and report ML, permission, simulation, and static evidence in one pass."""

import os
import time

from preshield.decoder import decode
from preshield.permissions import analyze as permission_analysis
from preshield.static_analysis import analyze as static_analysis
from preshield.ml import predict
from preshield.rpc import RPCAdapter

# ------------------------------------------------------------------ library
DEFAULT_SENDER    = "0x" + "ef" * 20
DEFAULT_SPENDER   = "0x" + "ab" * 20
DEFAULT_RECIPIENT = "0x" + "cd" * 20

def _addr(a):   return a[2:].lower().rjust(64, "0")
def _uint(n):   return format(n, "064x")

MAX_UINT_HEX = "f" * 64

CANDIDATES = [
    {"name": "approve(spender, MAX_UINT)",          "kind": "unlimited_approval",
     "data": "0x095ea7b3" + _addr(DEFAULT_SPENDER) + MAX_UINT_HEX, "value": "0x0",
     "note": "Unlimited ERC-20 spending authority."},
    {"name": "approve(spender, 10^18)",             "kind": "finite_approval",
     "data": "0x095ea7b3" + _addr(DEFAULT_SPENDER) + _uint(10**18), "value": "0x0",
     "note": "Finite ERC-20 spending authority."},
    {"name": "setApprovalForAll(operator, true)",   "kind": "operator_approval",
     "data": "0xa22cb465" + _addr(DEFAULT_SPENDER) + _uint(1), "value": "0x0",
     "note": "Collection-wide NFT management authority."},
    {"name": "increaseAllowance(spender, MAX_UINT)", "kind": "increase_allowance",
     "data": "0x39509351" + _addr(DEFAULT_SPENDER) + MAX_UINT_HEX, "value": "0x0",
     "note": "Increases allowance by the maximum amount."},
    {"name": "transferFrom(sender, recipient, MAX)", "kind": "transfer_from",
     "data": "0x23b872dd" + _addr(DEFAULT_SENDER) + _addr(DEFAULT_RECIPIENT) + MAX_UINT_HEX,
     "value": "0x0", "note": "Moves tokens via an existing allowance."},
    {"name": "transfer(recipient, MAX_UINT)",       "kind": "transfer",
     "data": "0xa9059cbb" + _addr(DEFAULT_RECIPIENT) + MAX_UINT_HEX, "value": "0x0",
     "note": "Sends the caller's maximum balance."},
    {"name": "deposit() with 1 wei",                "kind": "value_call",
     "data": "0xd0e30db0", "value": "0x1",
     "note": "Value-bearing call to a deposit-style function."},
    {"name": "withdraw(MAX_UINT)",                  "kind": "withdraw",
     "data": "0x2e1a7d4d" + MAX_UINT_HEX, "value": "0x0",
     "note": "Withdraws the maximum possible amount."},
    {"name": "mint(caller, MAX_UINT)",              "kind": "mint",
     "data": "0x40c10f19" + _addr(DEFAULT_SENDER) + MAX_UINT_HEX, "value": "0x0",
     "note": "Mints tokens to the caller."},
    {"name": "owner()",                             "kind": "admin_probe",
     "data": "0x8da5cb5b", "value": "0x0",
     "note": "Reads the owner — informational."},
]

# -------------------------------------------------------------- rpc helpers
def _build_adapter(chain_id):
    if not os.environ.get("PRESHIELD_RPC_URL"):
        return None, "PRESHIELD_RPC_URL not configured"
    try:
        a = RPCAdapter(intent=None)
        if chain_id is not None and a.chain != chain_id:
            return None, f"Chain mismatch: RPC is on chain {a.chain}, request wanted {chain_id}"
        return a, None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def _detect_erc20(adapter, address):
    """Best-effort ERC-20 detection via standard view functions."""
    if not adapter or not address:
        return False
    probes = ["0x06fdde03", "0x95d89b41", "0x313ce567", "0x18160ddd"]
    hits = 0
    for data in probes:
        try:
            r = adapter.rpc("eth_call", [{"to": address, "data": data}, adapter.tag])
            if r and r != "0x":
                hits += 1
        except Exception:
            pass
    return hits >= 3

# --------------------------------------------------------------------- sweep
def sweep(address, bytecode, sender, chain_id):
    started = time.time()

    # --- ML ---------------------------------------------------------------
    ml = predict(bytecode)

    # --- static -----------------------------------------------------------
    stat = static_analysis(bytecode)

    # --- adapter (optional) ----------------------------------------------
    adapter, adapter_err = (None, "no address provided")
    if address:
        adapter, adapter_err = _build_adapter(chain_id)
        if adapter and not adapter.registry.get(address.lower()):
            if _detect_erc20(adapter, address):
                adapter.registry[address.lower()] = "ERC20"

    # --- permissions + simulation per candidate --------------------------
    permission_hits = []
    sim_results = []

    for cand in CANDIDATES:
        tx = {
            "from": sender or DEFAULT_SENDER,
            "to": address or ("0x" + "00" * 20),
            "data": cand["data"],
            "value": cand["value"],
        }

        # context (best effort)
        ctx = {"code": bytecode}
        if adapter:
            try:
                ctx = adapter.context(tx)
            except Exception as e:
                ctx["context_error"] = f"{type(e).__name__}: {e}"

        # decode
        d = None
        try:
            d = decode(tx, ctx.get("token_standard"), ctx.get("contract_type"))
        except Exception as e:
            permission_hits.append({
                "candidate": cand["name"], "kind": cand["kind"], "note": cand["note"],
                "error": f"{type(e).__name__}: {e}",
            })

        # permissions
        if d is not None:
            try:
                perms = permission_analysis(d, ctx)
                permission_hits.append({
                    "candidate": cand["name"], "kind": cand["kind"], "note": cand["note"],
                    "function": d.get("function"), "signals": perms,
                })
            except Exception as e:
                permission_hits.append({
                    "candidate": cand["name"], "kind": cand["kind"], "note": cand["note"],
                    "error": f"{type(e).__name__}: {e}",
                })

        # simulation
        if adapter:
            try:
                r = adapter.simulate(tx)
                sim_results.append({
                    "candidate": cand["name"], "kind": cand["kind"], "note": cand["note"],
                    "status": r.get("status"),
                    "effects_complete": r.get("effects_complete"),
                    "changes": r.get("changes"),
                    "trace_status": r.get("trace_status"),
                    "state_diff_status": r.get("state_diff_status"),
                })
            except Exception as e:
                sim_results.append({
                    "candidate": cand["name"], "kind": cand["kind"],
                    "error": f"{type(e).__name__}: {e}",
                })

    # --- fusion -----------------------------------------------------------
    ml_alert = ml.get("status") == "scored" and ml.get("alert") is True

    # Build a lookup from candidate name to simulation status
    sim_status = {}
    for s in sim_results:
        sim_status[s.get("candidate")] = s.get("status")

    # A permission signal only counts if the contract actually accepted the call.
    # If the RPC is not configured, we cannot verify, so we fall back to counting it
    # but flag it as "unverified".
    perm_dangerous = []
    perm_unverified = []
    for h in permission_hits:
        signals_high = [s for s in h.get("signals", []) if s.get("severity") == "high_exposure"]
        if not signals_high:
            continue
        status = sim_status.get(h["candidate"])
        if status == "success":
            perm_dangerous.append(h["candidate"])
        elif status is None:
            # no simulation was run (RPC disabled) — cannot verify
            perm_unverified.append(h["candidate"])
        else:
            # call reverted: the contract does not implement this function
            pass

    sim_success = [s for s in sim_results if s.get("status") == "success"]
    sim_with_changes = [s for s in sim_success if s.get("changes")]

    reasons = []
    if perm_dangerous:
        reasons.append({
            "kind": "permission_exposure",
            "text": f"{len(perm_dangerous)} call(s) succeeded and would grant broad authority: "
                    + ", ".join(perm_dangerous),
        })
    if perm_unverified and not perm_dangerous:
        reasons.append({
            "kind": "permission_unverified",
            "text": f"{len(perm_unverified)} candidate(s) matched a broad-authority pattern, "
                    "but the RPC was unavailable to verify the contract implements them.",
        })
    if sim_with_changes:
        reasons.append({
            "kind": "simulated_effects",
            "text": f"{len(sim_with_changes)} candidate(s) produced observed state changes.",
        })
    if ml_alert:
        reasons.append({
            "kind": "contract_model_evidence",
            "text": f"Bytecode model alert (score {ml['score']:.3f} >= threshold {ml['threshold']}).",
        })
    if not reasons:
        reasons.append({
            "kind": "no_warning",
            "text": "No tested candidate produced a warning. This is not a safety guarantee.",
        })

    if perm_dangerous or sim_with_changes or ml_alert:
        decision = "WARNING"
    elif perm_unverified or stat.get("candidate"):
        decision = "UNKNOWN"
    else:
        decision = "NO_OBSERVED_WARNING"    

    size = (len(bytecode) - 2) // 2 if bytecode.startswith("0x") else len(bytecode) // 2

    return {
        "schema_version": 1,
        "address": address,
        "sender": sender,
        "chain_id": adapter.chain if adapter else None,
        "bytecode_size": size,
        "decision": decision,
        "reasons": reasons,
        "cards": {
            "ml": {
                "status": ml.get("status"), "score": ml.get("score"),
                "threshold": ml.get("threshold"), "alert": ml.get("alert"),
                "reason": ml.get("reason"), "contributions": ml.get("contributions"),
            },
            "permissions": {
                "tested": len(CANDIDATES),
                "dangerous_found": len(perm_dangerous),
                "unverified_found": len(perm_unverified),
                "hits": permission_hits,
            },
            "simulation": {
                "available": adapter is not None,
                "unavailable_reason": adapter_err,
                "tested": len(sim_results),
                "succeeded": len(sim_success),
                "with_changes": len(sim_with_changes),
                "results": sim_results,
            },
            "static": stat,
        },
        "duration_ms": (time.time() - started) * 1000,
    }
