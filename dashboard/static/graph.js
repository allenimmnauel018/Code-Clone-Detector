fetch('/results/clone_results.json')
  .then(response => response.json())
  .then(data => {
    console.log('Loaded clone data:', data);

    // -----------------------------
    // 1. Chart.js: Score Summary
    // -----------------------------
    const ctx = document.getElementById('scoreChart').getContext('2d');
    const labels = data.map(group => `Group ${group.group_id}`);
    const scores = data.map(group => group.score.toFixed(3));

    new Chart(ctx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          label: 'Clone Score',
          data: scores,
          backgroundColor: 'rgba(54, 162, 235, 0.6)',
          borderColor: 'rgba(54, 162, 235, 1)',
          borderWidth: 1
        }]
      },
      options: {
        scales: {
          y: { beginAtZero: true, max: 1 }
        }
      }
    });

    // -----------------------------
    // 2. D3.js: Force-directed graph
    // -----------------------------
    const width = 800, height = 600;
    const svg = d3.select('#cloneGraph')
                  .attr('width', width)
                  .attr('height', height);

    // Prepare nodes and links
    const nodes = [];
    const links = [];
    data.forEach(group => {
      group.functions.forEach(func => {
        if (!nodes.some(n => n.id === func)) nodes.push({ id: func });
      });
      if (group.functions.length === 2) {
        links.push({
          source: group.functions[0],
          target: group.functions[1],
          value: group.score
        });
      }
    });

    const simulation = d3.forceSimulation(nodes)
                         .force('link', d3.forceLink(links).id(d => d.id).distance(150))
                         .force('charge', d3.forceManyBody().strength(-300))
                         .force('center', d3.forceCenter(width / 2, height / 2));

    const link = svg.append('g')
                    .attr('stroke', '#aaa')
                    .selectAll('line')
                    .data(links)
                    .join('line')
                    .attr('stroke-width', d => d.value * 5);

    const node = svg.append('g')
                    .attr('stroke', '#fff')
                    .attr('stroke-width', 1.5)
                    .selectAll('circle')
                    .data(nodes)
                    .join('circle')
                    .attr('r', 15)
                    .attr('fill', '#ff5722')
                    .call(drag(simulation));

    const label = svg.append('g')
                     .selectAll('text')
                     .data(nodes)
                     .join('text')
                     .text(d => d.id)
                     .attr('font-size', 10)
                     .attr('dx', 12)
                     .attr('dy', 4);

    simulation.on('tick', () => {
      link.attr('x1', d => d.source.x)
          .attr('y1', d => d.source.y)
          .attr('x2', d => d.target.x)
          .attr('y2', d => d.target.y);

      node.attr('cx', d => d.x)
          .attr('cy', d => d.y);

      label.attr('x', d => d.x)
           .attr('y', d => d.y);
    });

    function drag(sim) {
      function dragstarted(event, d) {
        if (!event.active) sim.alphaTarget(0.3).restart();
        d.fx = d.x;
        d.fy = d.y;
      }

      function dragged(event, d) {
        d.fx = event.x;
        d.fy = event.y;
      }

      function dragended(event, d) {
        if (!event.active) sim.alphaTarget(0);
        d.fx = null;
        d.fy = null;
      }

      return d3.drag()
               .on('start', dragstarted)
               .on('drag', dragged)
               .on('end', dragended);
    }

  })
  .catch(err => console.error('Error loading clone results:', err));
