"""Cross-Case Entity Correlation Graph Engine powered by NetworkX."""

from __future__ import annotations

from typing import Any

import networkx as nx

from backend import db

CORRELATED_IOC_TYPES = {"UPI", "PHONE", "URL", "BANK_ACCOUNT", "IFSC", "CRYPTO_WALLET"}


def _ioc_node_id(ioc_type: str, value: str) -> str:
    return f"IOC::{ioc_type.upper()}::{value.strip().lower()}"


def build_correlation_graph() -> nx.Graph:
    """Build bipartite NetworkX graph linking case_id nodes to extracted IoC nodes."""
    G = nx.Graph()
    cases = db.list_cases(sort_by_risk=True)
    all_iocs = db.get_all_iocs()

    case_map: dict[str, dict[str, Any]] = {}
    for case in cases:
        cid = case["case_id"]
        case_map[cid] = case
        G.add_node(
            cid,
            node_type="CASE",
            label=f"Case {cid[:8]}",
            platform=case.get("platform", "Simulator"),
            scam_type=case.get("scam_type", "unknown"),
            language=case.get("language_detected", "English"),
            risk_score=case.get("risk_score", 1),
            risk_level=case.get("risk_level", "LOW"),
            status=case.get("status", "ACTIVE"),
        )

    for ioc in all_iocs:
        cid = ioc["case_id"]
        ioc_type = str(ioc["ioc_type"]).upper()
        value = str(ioc["value"]).strip()
        if cid not in case_map or ioc_type not in CORRELATED_IOC_TYPES or not value:
            continue
        nid = _ioc_node_id(ioc_type, value)
        if not G.has_node(nid):
            G.add_node(
                nid,
                node_type="IOC",
                ioc_type=ioc_type,
                value=value,
                label=f"{ioc_type}: {value}",
            )
        G.add_edge(cid, nid, relation=f"EXTRACTED_{ioc_type}", confidence=ioc.get("confidence", 0.9))

    # Annotate shared IoC nodes (degree >= 2) as syndicate connectors
    for node, attrs in G.nodes(data=True):
        if attrs.get("node_type") == "IOC":
            linked_cases = [n for n in G.neighbors(node) if G.nodes[n].get("node_type") == "CASE"]
            attrs["case_count"] = len(linked_cases)
            attrs["is_syndicate_link"] = len(linked_cases) >= 2
        else:
            attrs["is_syndicate_link"] = any(
                G.degree(nb) >= 2 for nb in G.neighbors(node)
            )

    return G


def find_case_syndicate_links(case_id: str) -> list[dict[str, Any]]:
    """Return all other cases sharing at least one IoC with the specified case."""
    G = build_correlation_graph()
    if not G.has_node(case_id):
        return []

    links: list[dict[str, Any]] = []
    for ioc_node in G.neighbors(case_id):
        ioc_attrs = G.nodes[ioc_node]
        if ioc_attrs.get("node_type") != "IOC":
            continue
        for other in G.neighbors(ioc_node):
            if other == case_id or G.nodes[other].get("node_type") != "CASE":
                continue
            other_attrs = G.nodes[other]
            links.append(
                {
                    "ioc_type": ioc_attrs.get("ioc_type"),
                    "value": ioc_attrs.get("value"),
                    "linked_case_id": other,
                    "linked_platform": other_attrs.get("platform"),
                    "linked_scam_type": other_attrs.get("scam_type"),
                    "linked_risk_score": other_attrs.get("risk_score"),
                    "linked_risk_level": other_attrs.get("risk_level"),
                }
            )
    return links


def get_graph_payload() -> dict[str, Any]:
    """Serialize NetworkX correlation graph and syndicate clusters for API & dashboard."""
    G = build_correlation_graph()

    nodes: list[dict[str, Any]] = []
    for node_id, attrs in G.nodes(data=True):
        entry = {"id": node_id, "degree": G.degree(node_id)}
        entry.update(attrs)
        nodes.append(entry)

    edges: list[dict[str, Any]] = []
    for u, v, attrs in G.edges(data=True):
        is_shared = bool(
            (G.nodes[u].get("node_type") == "IOC" and G.nodes[u].get("is_syndicate_link"))
            or (G.nodes[v].get("node_type") == "IOC" and G.nodes[v].get("is_syndicate_link"))
        )
        edges.append(
            {
                "source": u,
                "target": v,
                "relation": attrs.get("relation", "LINKED"),
                "confidence": attrs.get("confidence", 0.9),
                "is_syndicate_edge": is_shared,
            }
        )

    # Identify shared IoCs and organized syndicate clusters (connected components with >=2 cases)
    shared_iocs = [
        {
            "ioc_type": attrs["ioc_type"],
            "value": attrs["value"],
            "case_count": attrs["case_count"],
            "linked_cases": [
                n for n in G.neighbors(nid) if G.nodes[n].get("node_type") == "CASE"
            ],
        }
        for nid, attrs in G.nodes(data=True)
        if attrs.get("node_type") == "IOC" and attrs.get("is_syndicate_link")
    ]

    clusters: list[dict[str, Any]] = []
    for idx, comp in enumerate(nx.connected_components(G), start=1):
        comp_cases = [n for n in comp if G.nodes[n].get("node_type") == "CASE"]
        comp_shared = [
            G.nodes[n]["value"]
            for n in comp
            if G.nodes[n].get("node_type") == "IOC" and G.nodes[n].get("is_syndicate_link")
        ]
        if len(comp_cases) >= 2:
            clusters.append(
                {
                    "cluster_id": f"SYNDICATE-{idx:02d}",
                    "case_count": len(comp_cases),
                    "case_ids": comp_cases,
                    "shared_iocs": comp_shared,
                }
            )

    return {
        "summary": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "total_shared_iocs": len(shared_iocs),
            "syndicate_clusters_count": len(clusters),
        },
        "nodes": nodes,
        "edges": edges,
        "shared_iocs": shared_iocs,
        "syndicate_clusters": clusters,
    }
