async function loadGraph() {
  const url = "/graph_data";
  const res = await fetch(url);
  if (!res.ok) {
    document.getElementById('network').innerText = 'Failed to load graph data: ' + res.status;
    return;
  }
  const data = await res.json();
  const nodes = new vis.DataSet(data.nodes.map(n => ({id: n.id, label: n.label, group: n.group})));
  const edges = new vis.DataSet(data.edges.map(e => ({from: e.from, to: e.to, label: e.label, title: e.title, arrows:'to'})));
  const container = document.getElementById('network');
  const options = {
    nodes: { shape: 'dot', size: 16 },
    layout: { improvedLayout: true },
    physics: { stabilization: true, barnesHut: {gravitationalConstant:-8000, springLength:250} },
    edges: { smooth: true, font: { align: 'middle' } },
    interaction: { hover: true }
  };
  const network = new vis.Network(container, { nodes, edges }, options);

  // refresh graph every 30 seconds to reflect expiry/removals
  setInterval(async () => {
    const r = await fetch(url);
    const updated = await r.json();
    nodes.update(updated.nodes.map(n => ({id: n.id, label: n.label, group: n.group})));
    // replace edges wholesale
    edges.clear();
    edges.add(updated.edges.map(e => ({from: e.from, to: e.to, label: e.label, title: e.title, arrows:'to'})));
  }, 30000);
}

document.addEventListener('DOMContentLoaded', loadGraph);
