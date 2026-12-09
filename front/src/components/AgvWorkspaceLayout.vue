<template><section class="readonly-panel"><button :aria-expanded="open" @click="open=!open" data-testid="dashboard-toggle">{{ open ? '收合' : '展開' }}唯讀 Dashboard</button><div v-show="open" :inert="!open" :aria-hidden="!open" class="dashboard-content"><slot /></div></section></template>
<script setup>import { ref } from 'vue'; const open=ref(true);</script>
<style scoped>.readonly-panel{min-width:0}.dashboard-content{max-height:75vh;overflow:auto;overscroll-behavior:contain}button{padding:8px;margin:8px 0}@media(max-width:700px){.dashboard-content{max-height:60vh}}</style>
