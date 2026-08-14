import networkx as nx
from typing import Dict, List, Set, Any, Optional
from repolens.graph.nodes import Node, NodeType
from repolens.graph.edges import Edge, EdgeType


class RepositoryGraphEngine:
    def __init__(self):
        self.graph = nx.DiGraph()

    def clear(self):
        self.graph.clear()

    def add_node(self, node: Node):
        self.graph.add_node(
            node.id,
            label=node.label,
            type=node.type.value,
            properties=node.properties,
        )

    def add_edge(self, edge: Edge):
        if self.graph.has_node(edge.source) and self.graph.has_node(edge.target):
            self.graph.add_edge(
                edge.source,
                edge.target,
                type=edge.type.value,
                properties=edge.properties,
            )

    def remove_node(self, node_id: str):
        if self.graph.has_node(node_id):
            self.graph.remove_node(node_id)

    def remove_nodes_for_file(self, file_path: str):
        """Remove all nodes and edges belonging to or contained within a specific file."""
        nodes_to_remove = []
        for n, data in self.graph.nodes(data=True):
            if n == f"file:{file_path}" or data.get("properties", {}).get("file_path") == file_path:
                nodes_to_remove.append(n)

        for n in nodes_to_remove:
            self.graph.remove_node(n)

    def get_node(self, node_id: str) -> Optional[Node]:
        if not self.graph.has_node(node_id):
            return None
        data = self.graph.nodes[node_id]
        return Node(
            id=node_id,
            label=data["label"],
            type=NodeType(data["type"]),
            properties=data.get("properties", {}),
        )

    def get_all_nodes(self) -> List[Node]:
        nodes = []
        for n, data in self.graph.nodes(data=True):
            nodes.append(
                Node(
                    id=n,
                    label=data["label"],
                    type=NodeType(data["type"]),
                    properties=data.get("properties", {}),
                )
            )
        return nodes

    def get_all_edges(self) -> List[Edge]:
        edges = []
        for u, v, data in self.graph.edges(data=True):
            edges.append(
                Edge(
                    source=u,
                    target=v,
                    type=EdgeType(data["type"]),
                    properties=data.get("properties", {}),
                )
            )
        return edges

    def get_summary(self) -> Dict[str, Any]:
        node_type_counts: Dict[str, int] = {}
        for _, data in self.graph.nodes(data=True):
            ntype = data.get("type", "Unknown")
            node_type_counts[ntype] = node_type_counts.get(ntype, 0) + 1

        edge_type_counts: Dict[str, int] = {}
        for _, _, data in self.graph.edges(data=True):
            etype = data.get("type", "Unknown")
            edge_type_counts[etype] = edge_type_counts.get(etype, 0) + 1

        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "nodes_by_type": node_type_counts,
            "edges_by_type": edge_type_counts,
        }

    def get_neighborhood(self, node_id: str, depth: int = 1) -> Dict[str, Any]:
        """Extract a subgraph surrounding a given node up to specified hop depth."""
        if not self.graph.has_node(node_id):
            return {"nodes": [], "edges": []}

        sub_nodes: Set[str] = {node_id}
        current_layer: Set[str] = {node_id}

        for _ in range(depth):
            next_layer: Set[str] = set()
            for n in current_layer:
                # Predecessors and successors
                neighbors = set(self.graph.predecessors(n)).union(set(self.graph.successors(n)))
                next_layer.update(neighbors)
            sub_nodes.update(next_layer)
            current_layer = next_layer

        subgraph = self.graph.subgraph(sub_nodes)

        res_nodes = []
        for n, data in subgraph.nodes(data=True):
            res_nodes.append(
                {
                    "id": n,
                    "label": data["label"],
                    "type": data["type"],
                    "properties": data.get("properties", {}),
                }
            )

        res_edges = []
        for u, v, data in subgraph.edges(data=True):
            res_edges.append(
                {
                    "source": u,
                    "target": v,
                    "type": data["type"],
                    "properties": data.get("properties", {}),
                }
            )

        return {"nodes": res_nodes, "edges": res_edges}

    def search_nodes(self, query: str) -> List[Node]:
        """Search nodes by label or file_path property."""
        query_lower = query.lower()
        matched = []
        for n, data in self.graph.nodes(data=True):
            label = data.get("label", "").lower()
            prop_file = data.get("properties", {}).get("file_path", "").lower()
            if query_lower in label or query_lower in prop_file:
                matched.append(
                    Node(
                        id=n,
                        label=data["label"],
                        type=NodeType(data["type"]),
                        properties=data.get("properties", {}),
                    )
                )
        return matched

    def export_elements(self) -> Dict[str, Any]:
        """Export graph format for web visualizer."""
        nodes = []
        for n, data in self.graph.nodes(data=True):
            nodes.append(
                {
                    "data": {
                        "id": n,
                        "label": data["label"],
                        "type": data["type"],
                        **data.get("properties", {}),
                    }
                }
            )

        edges = []
        for u, v, data in self.graph.edges(data=True):
            edges.append(
                {
                    "data": {
                        "id": f"{u}->{v}:{data['type']}",
                        "source": u,
                        "target": v,
                        "type": data["type"],
                    }
                }
            )

        return {"nodes": nodes, "edges": edges}
