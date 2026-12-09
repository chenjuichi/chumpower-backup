import { createRouter, createWebHistory } from 'vue-router';

import { getRouteKeyByRoute, tryAcquireRouteLock, startHeartbeat, releaseRouteLock } from '../mixins/routeTabLock.js';

import Home from '../views/HomeView.vue'
import About from '../views/AboutView.vue'

import Animation from '../views/Animation3.vue';

import A from '../views/a.vue';
import B from '../views/InformationForProcess.vue';
import C from '../views/InformationForAssem.vue';
import D from '../views/d.vue';

import E from '../views/MaterialListForProcess.vue';
import F from '../views/MaterialListForAssem.vue';
import G01 from '../views/PickReportForAssembleBegin.vue';
import G01C from '../views/PickReportForAssembleEnd.vue';
import G01D from '../views/PickReportForAssembleError.vue';
//import G01D from '../views/g01d.vue';
//import G1 from '../views/g1.vue';
import G1 from '../views/WarehouseForAssemble.vue';
import G2 from '../views/g2.vue';
import G3 from '../views/g3.vue';
//import H1 from '../views/h1.vue';
import H1 from '../views/PickReportForProcessBegin.vue';
//import H2 from '../views/h2.vue';
import H2 from '../views/PickReportForProcessEnd.vue';
import H3 from '../views/h3.vue';
//import J1 from '../views/dataForMachine.vue';
import J1 from '../views/SocketTest.vue';
import J2 from '../views/dataForAssemble.vue';
import J3 from '../views/dataForProcessAlarm.vue';
import J4 from '../views/dataForMachineAlarm.vue';

//import MyTable from '../views/MyTable.vue';
//import LoginRegister from '@/views/LoginRegister.vue';
//import LoginRegister from '../views/LoginForm2.vue';
import LoginRegister from '../views/LoginForm3.vue';

import QrLogin from '../views/QrLogin.vue';   // 20260902版

import Employer from '../views/Employer.vue';
import Main from '../views/Main.vue';
import NotFound from '../views/NotFound.vue';   // 404 Not Found 頁面

import UploadXlsFile from '../views/UploadXlsFile.vue';   // 404 Not Found 頁面

import AgentChat from '../views/AgentChat.vue';   // 20260923
import AgvViewer from '../components/BlendWorkspace.vue';  // 20261022


// 要上鎖的路由（不允許同時多分頁開）
const LOCKED_ROUTE_NAMES = new Set(['G01']);

const routes = [
  { path: '/', name: 'Animation', component: Animation, meta: { hideNavAndFooter: true } },
  { path: '/login', name: 'LoginRegister', component: LoginRegister, meta: { hideNavAndFooter: true } },

  { path: '/qr-login', name: 'QrLogin', component: QrLogin, meta: { hideNavAndFooter: true } },

  //{ path: '/', name: 'LoginRegister', component: LoginRegister, meta: { hideNavAndFooter: true } },
  //{ path: '/animation', name: 'Animation', component: Animation, meta: { hideNavAndFooter: true } },

  { path: '/main', name: 'Main', component: Main },
  { path: '/employer', name: 'Employer', component: Employer },
  { path: '/home', name: 'Home', component: Home },
  { path: '/about', name: 'About', component: About },
  { path: '/a', name: 'A', component: A },
  { path: '/b', name: 'B', component: B },
  { path: '/c', name: 'C', component: C },
  { path: '/d', name: 'D', component: D },
  { path: '/e', name: 'E', component: E },
  { path: '/f', name: 'F', component: F },
  { path: '/g01', name: 'G01', component: G01 },
  { path: '/g01c', name: 'G01C', component: G01C },
  { path: '/g01d', name: 'G01D', component: G01D },
  { path: '/g1', name: 'G1', component: G1 },
  { path: '/g2', name: 'G2', component: G2 },
  { path: '/g3', name: 'G3', component: G3 },
  { path: '/h1', name: 'H1', component: H1 },
  { path: '/h2', name: 'H2', component: H2 },
  { path: '/h3', name: 'H3', component: H3 },
  { path: '/j1', name: 'J1', component: J1 },
  { path: '/j2', name: 'J2', component: J2 },
  { path: '/j3', name: 'J3', component: J3 },
  { path: '/j4', name: 'J4', component: J4 },

  { path: '/upload', name: 'Upload', component: UploadXlsFile },

  { path: '/agent', name: 'AgentChat', component: AgentChat },    // 20260923

  { path: '/blend', name: 'AgvViewer', component: AgvViewer },  // 20261022

  { path: '/agv-cargo-demo', name: 'AgvCargoVisualDemo', component: () => import('../components/AgvCargoVisualDemo.vue') },

  { path: '/blendg4', name: 'BlendG4StaticGeometry', component: () => import('../components/blendG4P/G4PStaticGeometryViewer.vue'), meta: { hideNavAndFooter: true } },

  { path: '/forklift-demo', name: 'ForkliftVisualDemo', component: () => import('../components/ForkliftVisualDemo.vue'), meta: { hideNavAndFooter: true } },

  { path: '/:pathMatch(.*)*', name: 'NotFound', component: NotFound, meta: { hideNavAndFooter: true } }, // 404 Not Found 路由
];

const router = createRouter({
  //history: createWebHistory(process.env.BASE_URL),
  history: createWebHistory(),                    // 基礎路徑預設值為 '/'
  routes
});

router.beforeEach((to, from, next) => {
  const toDepth = to.path.split('/').length;
  const fromDepth = from.path.split('/').length;
  to.meta.transitionName = toDepth < fromDepth ? 'slide-right' : 'slide-left';

  // 認證檢查邏輯
  let isAuthenticated = localStorage.getItem('Authenticated');
  if (isAuthenticated === null) {
    isAuthenticated = false; // 確保初始值為字串 'false'
    localStorage.setItem('Authenticated', isAuthenticated);
  } else {
    isAuthenticated = JSON.parse(isAuthenticated); // 將字串轉換為布爾值
  }

  console.log("routing is(to, from, auth):", to.name, from.name, isAuthenticated);

  // 檢查動畫頁面是否已經顯示過
  let isAnimationShow = localStorage.getItem('animationShow');
  //console.log("routing is(to, from, auth):", to.name, from.name);
  console.log("isAnimationShow:", isAnimationShow);

  // 檢查動畫頁面是否已經顯示過
  if (isAnimationShow === null) {
    console.log("routine step a...");
    isAnimationShow = false; // 確保初始值為字串 'false'
    localStorage.setItem('animationShow', isAnimationShow);  // 修改這裡的鍵名
    //let temp_show = localStorage.getItem('animationShow')
    //let temp_sess = JSON.parse(temp_show);
    //console.log("routine step a-1,", temp_show, typeof(temp_show), temp_sess, typeof(temp_sess));
    //next({ name: 'Animation' });
  } else {
    console.log("routine step b...")
    isAnimationShow = JSON.parse(isAnimationShow); // 將字串轉換為布爾值
  }

  console.log("to.name:", to.name)

  /*
  if (isAnimationShow == false && to.name !== 'Animation') {
    console.log("routine step 1... 跳轉到 Animation 頁面");

    isAnimationShow = true; // 確保初始值為字串 'false'
    localStorage.setItem('animationShow', isAnimationShow);

    console.log("routine step 1-1,",JSON.parse(localStorage.getItem('animationShow')));
    return next({ name: 'Animation' });   // 使用 return 結束邏輯，避免重複執行 next
  }
  */
  // 20260902版
  if (
    isAnimationShow == false && to.name !== 'Animation' && to.name !== 'QrLogin') {
    console.log("routine step 1... 跳轉到 Animation 頁面");

    isAnimationShow = true;

    localStorage.setItem('animationShow', isAnimationShow);

    console.log("routine step 1-1,", JSON.parse(localStorage.getItem('animationShow')));

    return next({ name: 'Animation' });
  }
  //

  // 檢查動畫頁面是否是 Animation
  if (to.name === 'Animation') {
    console.log("已進入動畫頁面");
    return next(); // 確保動畫頁面可以顯示
  }

  /*
  // 認證檢查邏輯
  if (to.name !== 'LoginRegister' && !isAuthenticated) {
    console.log("routine step 2... 跳轉到 LoginRegister 頁面");
    return next({ name: 'LoginRegister' });
  }
  */
  // 20260902版
  // ==================================================
  // 不需要登入即可進入的頁面
  // ==================================================
  const PUBLIC_ROUTE_NAMES = new Set(['Animation', 'LoginRegister', 'QrLogin']);

  // ==================================================
  // Authentication
  // ==================================================
  if (
    !PUBLIC_ROUTE_NAMES.has(to.name) && !isAuthenticated) {
    console.log('routine step 2...' + ' 跳轉到 LoginRegister 頁面');

    return next({name: 'LoginRegister'});
  }
  //

  // ✅ 登出：Main → LoginRegister 時，強制使用 slide-right（舊頁往右滑出）
  if (from.name === 'Main' && to.name === 'LoginRegister') {
    to.meta.transitionName = 'slide-right2';
  } else {
    // 你的既有邏輯（深度決定左右）
    const toDepth = to.path.split('/').length;
    const fromDepth = from.path.split('/').length;
    to.meta.transitionName = toDepth < fromDepth ? 'slide-right' : 'slide-left';
  }

  // === 要上鎖的路由（不允許同時多分頁開
  /*
  if (LOCKED_ROUTE_NAMES.has(to.name)) {
    const key = getRouteKeyByRoute(to);
    if (!tryAcquireRouteLock(key)) {
      // 發現另一個分頁已持有鎖 → 導回一個安全頁，並帶提示
      return next({ name: 'Main', query: { dup: '1', from: to.name } });
    }
    // 拿到鎖就啟動心跳
    startHeartbeat(key);
  }

  // 離開被鎖定頁面時，釋放鎖（避免殘留）
  if (LOCKED_ROUTE_NAMES.has(from.name)) {
    releaseRouteLock(getRouteKeyByRoute(from));
  }
  */
  // ===

  //} else {
    next();   // 正常跳轉到目標頁面
  //}

});

// 將所有路由的 path 和 name 儲存到 routerLinks
const routerLinks = routes.map(route => {
  return { path: route.path, name: route.name };
});

//•  export default 用於匯出模組的預設值，可以是變數、函數或class。導入時不需要使用大括弧，可以隨意命名。
//•  export 用於命名匯出，導入時需要使用大括弧並使用相同的名稱。
export { router, routerLinks };
//export default router;

