<script setup>
import { computed } from 'vue';

// 接收父组件传来的属性
const props = defineProps({
  angle: { type: Number, default: -45 }, // 指针角度
  isPerfect: { type: Boolean, default: false } // 是否完美
});

// 计算指针样式
const needleStyle = computed(() => ({
  transform: `translateX(-50%) rotate(${props.angle}deg)`
}));
</script>

<template>
  <div class="tuner-wrapper">
    <div class="gauge-wrap">
      <div class="gauge-arc"></div>
      <div class="gauge-center-line"></div>
      <div class="gauge-center-text">准</div>
      <div 
        class="gauge-needle" 
        :class="{ 'gauge-needle-perfect': isPerfect }"
        :style="needleStyle"
      ></div>
      <div class="gauge-bottom-dot"></div>
    </div>
  </div>
</template>

<style scoped>
.tuner-wrapper {
  position: relative;
  width: 100%;
  max-width: 320px;
  height: 160px;
  margin: 10px auto 0;
  flex-shrink: 0;
  display: flex;
  justify-content: center;
  align-items: flex-end;
}

.gauge-wrap {
  position: relative;
  width: 260px;
  height: 130px;
}

.gauge-arc {
  position: absolute;
  left: 50%;
  bottom: 0;
  width: 240px;
  height: 120px;
  transform: translateX(-50%);
  border-radius: 240px 240px 0 0;
  border: 16px solid #374151;
  border-bottom: none;
  box-sizing: border-box;
  opacity: 0.35;
}

.gauge-center-line {
  position: absolute;
  left: 50%;
  bottom: 0;
  width: 2px;
  height: 24px;
  transform: translateX(-50%);
  background: #6b7280;
}

.gauge-center-text {
  position: absolute;
  left: 50%;
  bottom: 96px;
  transform: translateX(-50%);
  font-size: 11px;
  color: #6b7280;
}

.gauge-needle {
  position: absolute;
  left: 50%;
  bottom: 0;
  width: 3px;
  height: 90px;
  border-radius: 999px;
  transform-origin: bottom center;
  transition: transform 0.1s ease-out;
  background: #f97373;
}

.gauge-needle-perfect {
  background: #22c55e;
  box-shadow: 0 0 14px rgba(34,197,94,0.9);
}

.gauge-bottom-dot {
  position: absolute;
  left: 50%;
  bottom: 0;
  width: 8px;
  height: 8px;
  border-radius: 999px;
  transform: translateX(-50%);
  background: #e5e7eb;
  z-index: 2;
}
</style>