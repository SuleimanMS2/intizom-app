<!--
  Sahifa ortidagi sekin suzuvchi rangli nurlar va yengil donadorlik.
  Ranglar ota elementdagi .brand klassidan olinadi (style.css).
  Ota element z-index qatlami ochishi kerak: ustidagi kontentga `relative z-[1]` bering.
-->
<template>
  <div class="aurora" aria-hidden="true">
    <span class="blob b1" />
    <span class="blob b2" />
    <span class="blob b3" />
    <span class="grain" />
  </div>
</template>

<style scoped>
.aurora {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  overflow: hidden;
}
.blob {
  position: absolute;
  width: 60vmax;
  height: 60vmax;
  border-radius: 9999px;
  will-change: transform;
}
.b1 {
  top: -28vmax;
  right: -18vmax;
  background: radial-gradient(closest-side, var(--aurora-1), transparent);
  animation: drift1 26s ease-in-out infinite alternate;
}
.b2 {
  top: 20vh;
  left: -26vmax;
  background: radial-gradient(closest-side, var(--aurora-2), transparent);
  animation: drift2 32s ease-in-out infinite alternate;
}
.b3 {
  bottom: -30vmax;
  right: 10vw;
  background: radial-gradient(closest-side, var(--aurora-3), transparent);
  animation: drift3 38s ease-in-out infinite alternate;
}
@keyframes drift1 {
  to {
    transform: translate(-14vmax, 12vmax) scale(1.15);
  }
}
@keyframes drift2 {
  to {
    transform: translate(16vmax, -8vmax) scale(0.9);
  }
}
@keyframes drift3 {
  to {
    transform: translate(-12vmax, -14vmax) scale(1.1);
  }
}
.grain {
  position: absolute;
  inset: 0;
  opacity: 0.035;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}
.dark .grain {
  opacity: 0.06;
}
@media (prefers-reduced-motion: reduce) {
  .blob {
    animation: none;
  }
}
</style>
