<template><section><h1>MES Monitor</h1><p>MES 唯讀資料來源尚未接入。本模式不可發送 AGV 控制命令。</p><AgvTaskDashboard :demo-task-dashboard="view" :source-mode="view.sourceMode" :connection="view.connection" :data-status="view.dataStatus" :source="view.source" /></section></template>
<script setup>
import AgvTaskDashboard from './AgvTaskDashboard.vue';
import state from './mes-monitor/readonly-state.cjs';
import adapter from './mes-monitor/dashboard-view.cjs';
const view=adapter.buildNoDataView(state.createNoData());
</script>
