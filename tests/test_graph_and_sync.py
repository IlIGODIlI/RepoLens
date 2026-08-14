from pathlib import Path
from repolens.graph.graph_engine import RepositoryGraphEngine
from repolens.graph.sync import GraphSyncEngine
from repolens.graph.nodes import Node, NodeType
from repolens.graph.edges import Edge, EdgeType
from repolens.analyzers.base import AnalysisResult, ClassSymbol, FunctionSymbol, ApiEndpointSymbol


def test_graph_operations_and_subgraph():
    engine = RepositoryGraphEngine()

    node_f = Node(id="file:auth.py", label="auth.py", type=NodeType.FILE)
    node_c = Node(id="class:auth.py:AuthManager", label="AuthManager", type=NodeType.CLASS)
    edge = Edge(source=node_f.id, target=node_c.id, type=EdgeType.DEFINES)

    engine.add_node(node_f)
    engine.add_node(node_c)
    engine.add_edge(edge)

    summary = engine.get_summary()
    assert summary["total_nodes"] == 2
    assert summary["total_edges"] == 1

    nb = engine.get_neighborhood(node_f.id, depth=1)
    assert len(nb["nodes"]) == 2
    assert len(nb["edges"]) == 1


def test_incremental_sync_creation_and_deletion():
    engine = RepositoryGraphEngine()
    sync = GraphSyncEngine(engine)

    result = AnalysisResult(
        file_path="service.py",
        language="python",
        classes=[ClassSymbol(name="DataService", line_start=1, line_end=10)],
        functions=[FunctionSymbol(name="fetch_data", line_start=12, line_end=15)],
    )

    sync.handle_file_created("service.py", result)
    summary = engine.get_summary()
    assert summary["total_nodes"] >= 3  # File + Class + Function

    # Test deletion eviction
    sync.handle_file_deleted("service.py")
    summary_after = engine.get_summary()
    assert summary_after["total_nodes"] == 0
