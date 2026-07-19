(function() {
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var bg2 = style.getPropertyValue('--bg2').trim();

  // --- Chart: 现有功能覆盖率 ---
  var chartCoverage = echarts.init(document.getElementById('chart-coverage'), null, { renderer: 'svg' });
  chartCoverage.setOption({
    tooltip: { appendToBody: true, trigger: 'item' },
    legend: { bottom: 0, textStyle: { color: muted } },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 8, borderColor: style.getPropertyValue('--bg').trim(), borderWidth: 2 },
      label: { show: false, position: 'center' },
      emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold', color: ink } },
      labelLine: { show: false },
      data: [
        { value: 75, name: '已实现 (v3.3)', itemStyle: { color: accent } },
        { value: 25, name: '待优化/新增', itemStyle: { color: bg2 } }
      ]
    }]
  });
  window.addEventListener('resize', function() { chartCoverage.resize(); });

  // --- Chart: Token优化效果对比 ---
  var chartToken = echarts.init(document.getElementById('chart-token'), null, { renderer: 'svg' });
  chartToken.setOption({
    tooltip: { appendToBody: true, trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: ['原始方案', '语义缓存', '模型路由', '提示词压缩', '本地优先', '综合优化'], axisLabel: { color: muted }, axisLine: { lineStyle: { color: rule } } },
    yAxis: { type: 'value', name: 'Token消耗(相对值)', axisLabel: { color: muted }, axisLine: { lineStyle: { color: rule } }, splitLine: { lineStyle: { color: rule } } },
    series: [{
      data: [100, 70, 55, 45, 30, 25],
      type: 'bar',
      itemStyle: { color: accent, borderRadius: [4, 4, 0, 0] }
    }]
  });
  window.addEventListener('resize', function() { chartToken.resize(); });

  // --- Chart: 优先级矩阵 ---
  var chartPriority = echarts.init(document.getElementById('chart-priority'), null, { renderer: 'svg' });
  chartPriority.setOption({
    tooltip: { appendToBody: true, formatter: function(p) { return p.data[3] + '<br/>价值: ' + p.data[0] + '<br/>难度: ' + p.data[1]; } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { name: '实现难度 →', type: 'value', min: 0, max: 10, axisLabel: { color: muted }, axisLine: { lineStyle: { color: rule } }, splitLine: { lineStyle: { color: rule } } },
    yAxis: { name: '业务价值 ↑', type: 'value', min: 0, max: 10, axisLabel: { color: muted }, axisLine: { lineStyle: { color: rule } }, splitLine: { lineStyle: { color: rule } } },
    series: [{
      type: 'scatter',
      symbolSize: function(d) { return d[2] * 8; },
      data: [
        [2, 9, 5, 'Ventoy多启动'],
        [3, 8, 4, '加密分区'],
        [4, 9, 6, '离线模型包'],
        [5, 7, 3, '云端同步'],
        [6, 8, 5, '国产化适配'],
        [7, 9, 4, '嵌入式支持'],
        [3, 6, 3, '仪表板增强'],
        [2, 7, 4, '自动更新'],
        [5, 8, 3, 'WSL2集成'],
        [4, 6, 2, '主题定制']
      ],
      itemStyle: { color: accent + 'cc' },
      label: { show: true, formatter: function(p) { return p.data[3]; }, position: 'top', fontSize: 10, color: ink }
    }]
  });
  window.addEventListener('resize', function() { chartPriority.resize(); });
})();
