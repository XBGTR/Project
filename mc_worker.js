'use strict';
/*
 * Minecraft Us Bulucu - mineflayer isci katmani (Node.js)
 * =======================================================
 * Python "beyin" (us_bulucu.py) bu dosyayi subprocess olarak baslatir.
 *
 *   stdout -> SADECE JSON satirlari (olaylar). Python bunlari okur.
 *   stderr -> insan-okur log (Python bunu ekrana yansitir).
 *
 * Gorevi: sunucuya normal oyuncu gibi baglanir, verilen rotayi YURUYEREK
 * gezer (dunyayi degistirmez), yuklenen chunk'larda sandik/varil/shulker/
 * beacon/spawner gibi bloklari bulup koordinatlariyla Python'a bildirir.
 *
 * Yalnizca standart oyun protokolu kullanilir: sunucunun her normal
 * istemciye zaten gonderdigi veri okunur. X-ray / hile / acik somurusu YOK.
 *
 * NOT: Bu dosyanin gomulu bir kopyasi minecraft_us_bulucu.py (tek dosya
 * surumu) icinde de var; burada degisiklik yaparsan onu da guncelle.
 */

const fs = require('fs');

function cikar(obj) {
  // stdout'a tek satir JSON yaz (olay akisi)
  try { process.stdout.write(JSON.stringify(obj) + '\n'); } catch (e) { /* yok say */ }
}
function log(...a) {
  process.stderr.write('[isci] ' + a.join(' ') + '\n');
}

// --- gerekli moduller ---
let mineflayer, pathfinderPkg;
try {
  mineflayer = require('mineflayer');
  pathfinderPkg = require('mineflayer-pathfinder');
} catch (e) {
  cikar({ type: 'error', olumcul: true, hata: 'modul_yok',
    mesaj: 'mineflayer bulunamadi. Proje klasorunde "npm install" calistirin.' });
  process.exit(1);
}
const { pathfinder, Movements, goals } = pathfinderPkg;

// --- ayarlari oku ---
const ayarYolu = process.argv[2];
let ayar = {};
try {
  ayar = JSON.parse(fs.readFileSync(ayarYolu, 'utf8'));
} catch (e) {
  cikar({ type: 'error', olumcul: true, hata: 'ayar_okunamadi', mesaj: String(e) });
  process.exit(1);
}

const sunucu = ayar.sunucu || {};
const tarama = ayar.tarama || {};
const HEDEF_ISIMLER = (ayar.hedef_bloklar && ayar.hedef_bloklar.length)
  ? ayar.hedef_bloklar : varsayilanHedefler();

function varsayilanHedefler() {
  const renkler = ['white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime',
    'pink', 'gray', 'light_gray', 'cyan', 'purple', 'blue', 'brown', 'green',
    'red', 'black'];
  const shulker = ['shulker_box'].concat(renkler.map((r) => r + '_shulker_box'));
  return [
    'chest', 'trapped_chest', 'ender_chest', 'barrel',
    'hopper', 'dropper', 'dispenser',
    'furnace', 'blast_furnace', 'smoker',
    'brewing_stand', 'beacon', 'crafter',
    'spawner', 'mob_spawner',
  ].concat(shulker);
}

// --- bot olustur ---
const botAyar = {
  host: sunucu.host || '127.0.0.1',
  port: sunucu.port || 25565,
  username: sunucu.kullanici_adi || 'TarayiciBot',
  auth: (sunucu.auth === 'microsoft') ? 'microsoft' : 'offline',
  hideErrors: true, // ham hata dokumunu bastir; yapisal 'error' olayini biz yayinliyoruz
  // Microsoft giris kodunu stdout'u bozmadan bildir:
  onMsaCode: (d) => {
    log('MICROSOFT GIRISI:', d && d.message);
    cikar({ type: 'auth', mesaj: d && d.message, url: d && d.verification_uri, kod: d && d.user_code });
  },
};
if (sunucu.surum) botAyar.version = sunucu.surum; // yoksa otomatik algila

cikar({ type: 'status', durum: 'baglaniyor', host: botAyar.host, port: botAyar.port });

const bot = mineflayer.createBot(botAyar);
bot.loadPlugin(pathfinder);

bot.on('error', (err) => {
  cikar({ type: 'error', hata: 'baglanti', mesaj: String((err && err.message) || err) });
});
bot.on('kicked', (reason) => {
  cikar({ type: 'error', hata: 'atildi', mesaj: String(reason) });
});
bot.on('end', (reason) => {
  cikar({ type: 'done', neden: String(reason || 'end') });
  process.exit(0);
});

bot.once('spawn', () => {
  const mcData = bot.registry || require('minecraft-data')(bot.version);

  // hedef blok isimlerini bu surumdeki id'lere cevir
  const idler = [];
  for (const isim of HEDEF_ISIMLER) {
    const b = mcData.blocksByName[isim];
    if (b) idler.push(b.id);
  }
  cikar({ type: 'status', durum: 'baglandi', surum: bot.version,
    hedef_blok_sayisi: idler.length, pozisyon: yuvarla(bot.entity.position) });
  if (!idler.length) {
    cikar({ type: 'error', hata: 'hedef_yok', mesaj: 'Bu surumde eslesen blok bulunamadi.' });
  }

  try { bot.settings.viewDistance = 'far'; } catch (e) { /* yok say */ }

  // hareket: DUNYAYI DEGISTIRME (kazma/blok koyma kapali) - sadece gozlem
  let hareket;
  try { hareket = new Movements(bot); }
  catch (e) { hareket = new Movements(bot, mcData); }
  hareket.canDig = false;
  hareket.allow1by1towers = false;
  hareket.allowParkour = true;
  hareket.scafoldingBlocks = [];
  bot.pathfinder.setMovements(hareket);

  const gorulen = new Set();
  const maxUzaklik = tarama.max_uzaklik || 100;
  const tarayAralik = tarama.tara_ms || 3000;
  const maxBlok = tarama.max_blok || 4000;

  function tara() {
    if (!idler.length) return;
    let bulunanlar;
    try {
      bulunanlar = bot.findBlocks({ matching: idler, maxDistance: maxUzaklik, count: maxBlok });
    } catch (e) { return; }
    for (const p of bulunanlar) {
      const anahtar = p.x + ',' + p.y + ',' + p.z;
      if (gorulen.has(anahtar)) continue;
      gorulen.add(anahtar);
      const blk = bot.blockAt(p);
      if (!blk) continue;
      cikar({ type: 'block', blok: blk.name, x: p.x, y: p.y, z: p.z, t: Date.now() });
    }
  }

  const tarayZaman = setInterval(tara, tarayAralik);
  const posZaman = setInterval(() => {
    if (bot.entity) {
      cikar({ type: 'pos', x: Math.round(bot.entity.position.x), z: Math.round(bot.entity.position.z) });
    }
  }, 2000);
  bot.on('end', () => { clearInterval(tarayZaman); clearInterval(posZaman); });

  // --- rota (waypoint listesi) ---
  const rota = (ayar.rota && ayar.rota.length)
    ? ayar.rota.slice()
    : kutuRota(bot.entity.position, tarama.kutu_yaricapi || 96);
  const dongu = !!tarama.dongu;

  async function rotayiYuru() {
    do {
      for (const nokta of rota) {
        const hx = nokta[0], hz = nokta[1];
        cikar({ type: 'status', durum: 'gidiyor', hedef: [hx, hz] });
        try {
          await bot.pathfinder.goto(new goals.GoalXZ(hx, hz));
        } catch (e) {
          cikar({ type: 'status', durum: 'ulasilamadi', hedef: [hx, hz],
            mesaj: String((e && e.message) || e) });
        }
        tara();
      }
    } while (dongu);
    tara();
    cikar({ type: 'status', durum: 'rota_bitti' });
    setTimeout(() => { cikar({ type: 'done', neden: 'rota_bitti' }); safeQuit('bitti'); }, tarayAralik + 500);
  }
  rotayiYuru().catch((e) => cikar({ type: 'error', hata: 'rota', mesaj: String((e && e.message) || e) }));
});

function yuvarla(v) { return { x: Math.round(v.x), y: Math.round(v.y), z: Math.round(v.z) }; }

function kutuRota(pos, r) {
  // spawn cevresinde kare seklinde bir devriye rotasi uret
  const x = Math.round(pos.x), z = Math.round(pos.z);
  return [[x + r, z + r], [x + r, z - r], [x - r, z - r], [x - r, z + r], [x, z]];
}

function safeQuit(neden) { try { bot.quit(neden); } catch (e) { process.exit(0); } }
process.on('SIGINT', () => { safeQuit('sigint'); setTimeout(() => process.exit(0), 300); });
process.on('SIGTERM', () => { safeQuit('sigterm'); setTimeout(() => process.exit(0), 300); });
