// ------------------- Load clone results -------------------
fetch('results/clone_results.json')
  .then(res => res.json())
  .then(data => {
    renderSummaryChart(data);
    renderCloneGraph(data);
    renderCloneTable(data);
  })
  .catch(err => console.error('Error loading clone results:', err));

// ------------------- Clone type distribution -------------------
function renderSummaryChart(data) {
  const typeCounts = data.reduce((acc, g) => {
    acc[g.type] = (acc[g.type] || 0) + 1;
    return acc;
  }, {});
  const ctx = document.getElementById('scoreChart').getContext('2d');
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: Object.keys(typeCounts),
      datasets: [{
        label: 'Number of clone pairs',
        data: Object.values(typeCounts),
        backgroundColor: ['#4caf50','#2196f3','#ff9800','#9c27b0']
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false }, title: { display: true, text: 'Clone Type Distribution' } }
    }
  });
}

// ------------------- Force-directed graph -------------------
function renderCloneGraph(data) {
  const svg = d3.select('#cloneGraph');
  const width = +svg.attr('width');
  const height = +svg.attr('height');

  const nodes = [];
  const nodeMap = {};
  const links = [];

  data.forEach(g => {
    g.functions.forEach(fn => {
      const key = fn.file + ':' + fn.lines;
      if (!nodeMap[key]) {
        nodeMap[key] = { id: key, name: fn.name, file: fn.file, lines: fn.lines };
        nodes.push(nodeMap[key]);
      }
    });
    links.push({
      source: g.functions[0].file + ':' + g.functions[0].lines,
      target: g.functions[1].file + ':' + g.functions[1].lines,
      type: g.type,
      score: g.score
    });
  });

  const colorScale = d3.scaleOrdinal()
    .domain(['Type-1','Type-2','Type-3','Type-4'])
    .range(['#4caf50','#2196f3','#ff9800','#9c27b0']);

  const simulation = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(links).id(d => d.id).distance(150))
    .force('charge', d3.forceManyBody().strength(-300))
    .force('center', d3.forceCenter(width / 2, height / 2));

  const link = svg.append('g')
    .selectAll('line')
    .data(links)
    .enter().append('line')
    .attr('stroke-width', 2)
    .attr('stroke', d => colorScale(d.type));

  const node = svg.append('g')
    .selectAll('circle')
    .data(nodes)
    .enter().append('circle')
    .attr('r', 15)
    .attr('fill', '#69b3a2')
    .call(d3.drag()
      .on('start', dragstarted)
      .on('drag', dragged)
      .on('end', dragended));

  const tooltip = d3.select('body').append('div')
    .attr('class', 'tooltip')
    .style('opacity', 0);

  node.on('mouseover', (event, d) => {
      tooltip.transition().duration(200).style('opacity', 0.9);
      tooltip.html(`<strong>${d.name}</strong><br>${d.file}<br>lines: ${d.lines}`)
        .style('left', (event.pageX + 10) + 'px')
        .style('top', (event.pageY - 28) + 'px');
    })
    .on('mouseout', () => tooltip.transition().duration(200).style('opacity', 0));

  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y);
    node
      .attr('cx', d => d.x)
      .attr('cy', d => d.y);
  });

  function dragstarted(event, d) { if (!event.active) simulation.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; }
  function dragged(event, d) { d.fx = event.x; d.fy = event.y; }
  function dragended(event, d) { if (!event.active) simulation.alphaTarget(0); d.fx = null; d.fy = null; }
}

// ------------------- Sort clone groups by type -------------------
function sortCloneGroupsByType(data) {
  const typeOrder = { "Type-1": 1, "Type-2": 2, "Type-3": 3, "Type-4": 4 };
  return data.sort((a, b) => typeOrder[a.type] - typeOrder[b.type]);
}

// ------------------- Render clone table -------------------
function renderCloneTable(data) {
  const sortedData = sortCloneGroupsByType(data);

  const container = document.getElementById('cloneTableContainer');
  container.innerHTML = `<h2>Clone Groups Table</h2>
                         <table id="cloneTable">
                           <thead>
                             <tr>
                               <th>Group ID</th>
                               <th>Type</th>
                               <th>Score</th>
                               <th>Function 1</th>
                               <th>Function 2</th>
                             </tr>
                           </thead>
                           <tbody></tbody>
                         </table>`;

  const tbody = container.querySelector('tbody');

  sortedData.forEach(g => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${g.group_id}</td>
      <td>${g.type}</td>
      <td>${g.score}</td>
      <td>${g.functions[0].name} (${g.functions[0].file}:${g.functions[0].lines})</td>
      <td>${g.functions[1].name} (${g.functions[1].file}:${g.functions[1].lines})</td>
    `;
    tbody.appendChild(tr);
  });
}
