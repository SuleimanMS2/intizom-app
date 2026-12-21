import type { CapacitorConfig } from '@capacitor/cli'

const config: CapacitorConfig = {
  appId: 'uz.intizom.app',
  appName: 'Intizom',
  webDir: 'dist',
  backgroundColor: '#F6F4EF',
  server: {
    androidScheme: 'https',
    // MVP: API hozircha lokal tarmoqda http orqali ishlaydi
    cleartext: true,
  },
  plugins: {
    // So'rovlar telefonning o'z tarmoq qatlami orqali ketadi: CORS va
    // "mixed content" (https ilova → http API) cheklovlari bo'lmaydi
    CapacitorHttp: { enabled: true },
    LocalNotifications: {
      smallIcon: 'ic_stat_intizom',
      iconColor: '#4F8A73',
    },
  },
  android: {
    // Android 15 (edge-to-edge): status bar va navigatsiya paneli ostiga chiqib ketmasin
    adjustMarginsForEdgeToEdge: 'auto',
  },
}

export default config
