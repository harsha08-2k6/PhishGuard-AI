"""NetworkX relationship graph builder for email entity correlation."""

from typing import Any, Dict, List

import networkx as nx

from app.services.email_parser import ParsedEmail


def build_relationship_graph(
    parsed: ParsedEmail,
    identity_report: Dict[str, Any],
    semantic_report: Dict[str, Any],
    url_report: Dict[str, Any],
) -> Dict[str, Any]:
    """Build a directed entity graph connecting sender, org claims, URLs, and requested actions."""
    graph = nx.DiGraph()
    inconsistencies: List[Dict[str, str]] = []

    def add_node(node_id: str, node_type: str, label: str) -> None:
        if node_id and not graph.has_node(node_id):
            graph.add_node(node_id, node_type=node_type, label=label)

    def add_edge(
        source: str,
        target: str,
        relationship: str,
        evidence: str,
        confidence_note: str = "direct_observation",
    ) -> None:
        if source and target:
            graph.add_edge(
                source,
                target,
                relationship=relationship,
                evidence=evidence,
                confidence_note=confidence_note,
            )

    sender_node = f"sender:{parsed.sender_email}" if parsed.sender_email else ""
    sender_dom_node = f"domain:{parsed.sender_domain}" if parsed.sender_domain else ""
    display_node = f"display:{parsed.display_name}" if parsed.display_name else ""
    claimed_org = identity_report.get("claimed_organisation")
    org_node = f"org:{claimed_org}" if claimed_org else ""
    reply_node = f"reply_to:{parsed.reply_to_email}" if parsed.reply_to_email else ""

    if sender_node:
        add_node(sender_node, "sender_address", parsed.sender_email)
    if sender_dom_node:
        add_node(sender_dom_node, "sender_domain", parsed.sender_domain)
        if sender_node:
            add_edge(sender_node, sender_dom_node, "sent_from", f"From address domain is {parsed.sender_domain}")

    if display_node:
        add_node(display_node, "display_name", parsed.display_name)
        if org_node:
            add_node(org_node, "claimed_organisation", str(claimed_org))
            add_edge(
                display_node,
                org_node,
                "claims_to_represent",
                f"Display name/content references '{claimed_org}'",
                confidence_note="unverified_claim",
            )
        if sender_node:
            add_edge(sender_node, display_node, "uses_display_name", f"Display name: '{parsed.display_name}'")

    if reply_node:
        add_node(reply_node, "reply_to_address", parsed.reply_to_email)
        if sender_node:
            add_edge(sender_node, reply_node, "replies_to", f"Reply-To header: {parsed.reply_to_email}")
        if parsed.reply_to_domain and parsed.sender_domain and parsed.reply_to_domain != parsed.sender_domain:
            reply_dom_node = f"domain:{parsed.reply_to_domain}"
            add_node(reply_dom_node, "reply_to_domain", parsed.reply_to_domain)
            add_edge(reply_node, reply_dom_node, "hosted_on", f"Reply-To domain is {parsed.reply_to_domain}")
            add_edge(
                sender_dom_node,
                reply_dom_node,
                "conflicts_with",
                f"Sender domain ({parsed.sender_domain}) differs from Reply-To domain ({parsed.reply_to_domain})",
                confidence_note="header_mismatch",
            )
            inconsistencies.append({
                "type": "sender_reply_to_domain_mismatch",
                "detail": f"Sender domain '{parsed.sender_domain}' conflicts with Reply-To domain '{parsed.reply_to_domain}'.",
            })

    # URL domain nodes
    for url_item in url_report.get("urls", []):
        host = url_item.get("hostname", "")
        if not host:
            continue
        url_node = f"url_domain:{host}"
        add_node(url_node, "url_domain", host)
        if sender_node:
            add_edge(sender_node, url_node, "links_to", f"Email contains link to {host}")

    # Requested action node
    req_action = semantic_report.get("requested_action")
    if req_action:
        action_node = f"action:{semantic_report.get('intent', 'unknown_intent')}"
        add_node(action_node, "requested_action", str(req_action))
        if sender_node:
            add_edge(
                sender_node,
                action_node,
                "requests",
                f"Intent '{semantic_report.get('intent')}'",
                confidence_note=f"semantic:{semantic_report.get('mode_used', 'unknown')}",
            )

    # Suspicious indicator nodes from identity + URL findings
    all_findings = identity_report.get("findings", []) + url_report.get("findings", [])
    for f in all_findings:
        if f.get("kind") == "suspicious_signal":
            ind_node = f"indicator:{f.get('signal_key')}"
            add_node(ind_node, "suspicious_indicator", f.get("title", "Indicator"))
            if sender_node:
                add_edge(sender_node, ind_node, "exhibits_signal", f.get("evidence", ""), confidence_note="technical_signal")
            if org_node and "mismatch" in f.get("signal_key", ""):
                add_edge(org_node, sender_dom_node, "conflicts_with", f.get("evidence", ""), confidence_note="identity_mismatch")
                inconsistencies.append({
                    "type": f.get("signal_key", "identity_mismatch"),
                    "detail": f.get("reason", ""),
                })

    nodes = [
        {"id": nid, "type": attrs.get("node_type", ""), "label": attrs.get("label", nid)}
        for nid, attrs in graph.nodes(data=True)
    ]
    edges = [
        {
            "source": src,
            "target": dst,
            "relationship": attrs.get("relationship", ""),
            "evidence": attrs.get("evidence", ""),
            "confidence_note": attrs.get("confidence_note", ""),
        }
        for src, dst, attrs in graph.edges(data=True)
    ]

    return {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
        "inconsistencies": inconsistencies,
    }
