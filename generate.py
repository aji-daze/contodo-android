#!/usr/bin/env python3
"""ConTodo の Android プロジェクト一式を、この1ファイルから書き出す。
GitHub Actions が実行して APK を作る。"""
import base64
import os
import urllib.request

ROOT = os.getcwd()
PKG_DIR = "app/src/main/java/app/contodo"
RES = "app/src/main/res"


def w(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ---------------------------------------------------------------- gradle
w("settings.gradle", r"""pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "ConTodo"
include ':app'
""")

w("build.gradle", r"""plugins {
    id 'com.android.application' version '8.7.3' apply false
}
""")

w("gradle.properties", r"""org.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8
android.useAndroidX=true
""")

w("app/build.gradle", r"""plugins {
    id 'com.android.application'
}

android {
    namespace 'app.contodo'
    compileSdk 35

    defaultConfig {
        applicationId 'app.contodo'
        minSdk 24
        targetSdk 34
        versionCode Integer.parseInt(System.getenv('VERSION_CODE') ?: '1')
        versionName '1.0.' + (System.getenv('VERSION_CODE') ?: '1')
    }

    signingConfigs {
        release {
            storeFile file('../signing.p12')
            storeType 'pkcs12'
            storePassword System.getenv('SIGNING_PASSWORD')
            keyAlias 'contodo'
            keyPassword System.getenv('SIGNING_PASSWORD')
        }
    }

    buildTypes {
        release {
            signingConfig signingConfigs.release
            minifyEnabled false
        }
    }

    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }

    lint {
        abortOnError false
        checkReleaseBuilds false
    }
}

tasks.withType(JavaCompile) {
    options.encoding = 'UTF-8'
}

dependencies {
    // レシートの文字を、端末の中で読む（日本語。モデルはアプリに同梱するので、ネットにつながなくても動く）
    implementation 'com.google.mlkit:text-recognition-japanese:16.0.1'
}
""")

# ---------------------------------------------------------------- manifest
w("app/src/main/AndroidManifest.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.VIBRATE" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.USE_EXACT_ALARM" />
    <uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" android:maxSdkVersion="32" />
    <!-- 画面時間を数えるための「使用状況へのアクセス」。ユーザーが端末の設定で許可したときだけ働く -->
    <uses-permission android:name="android.permission.PACKAGE_USAGE_STATS" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <!-- 目覚まし：鳴らし続ける・ロック画面の上に出す・鳴っている間は眠らせない -->
    <uses-permission android:name="android.permission.USE_FULL_SCREEN_INTENT" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />

    <!-- 画面時間にアプリ名を出すため、ランチャーに出るアプリを見えるようにする -->
    <queries>
        <intent>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
        </intent>
        <intent>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.HOME" />
        </intent>
        <!-- レシートを撮るカメラ -->
        <intent>
            <action android:name="android.media.action.IMAGE_CAPTURE" />
        </intent>
    </queries>

    <application
        android:allowBackup="false"
        android:icon="@mipmap/ic_launcher"
        android:label="ConTodo"
        android:theme="@style/AppTheme"
        android:usesCleartextTraffic="false">

        <activity
            android:name=".MainActivity"
            android:configChanges="orientation|screenSize|keyboard|keyboardHidden|smallestScreenSize|screenLayout|density"
            android:exported="true"
            android:launchMode="singleTask"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <receiver
            android:name=".CalendarWidget"
            android:exported="true"
            android:label="ConTodo カレンダー">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/calendar_widget_info" />
        </receiver>

        <receiver
            android:name=".PomodoroWidget"
            android:exported="true"
            android:label="ConTodo ポモドーロ">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/pomodoro_widget_info" />
        </receiver>

        <receiver
            android:name=".DayWidget"
            android:exported="true"
            android:label="ConTodo 今日の時間割">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/day_widget_info" />
        </receiver>

        <receiver
            android:name=".TimelineWidget"
            android:exported="true"
            android:label="ConTodo 今日の流れ">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/timeline_widget_info" />
        </receiver>

        <receiver
            android:name=".TasksWidget"
            android:exported="true"
            android:label="ConTodo やること">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/tasks_widget_info" />
        </receiver>

        <receiver
            android:name=".FocusWidget"
            android:exported="true"
            android:label="ConTodo 集中">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/focus_widget_info" />
        </receiver>

        <receiver
            android:name=".MoneyWidget"
            android:exported="true"
            android:label="ConTodo 家計簿">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/money_widget_info" />
        </receiver>

        <receiver
            android:name=".DetoxWidget"
            android:exported="true"
            android:label="ConTodo 画面時間">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/detox_widget_info" />
        </receiver>

        <receiver
            android:name=".AlarmReceiver"
            android:exported="false" />

        <receiver
            android:name=".DetoxReceiver"
            android:exported="false" />

        <!-- 再起動やアプリの更新のあとに、お知らせの予約をやり直す -->
        <receiver
            android:name=".BootReceiver"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
                <action android:name="android.intent.action.DATE_CHANGED" />
                <action android:name="android.intent.action.TIME_SET" />
                <action android:name="android.intent.action.TIMEZONE_CHANGED" />
            </intent-filter>
        </receiver>

        <!-- 目覚まし。directBootAware = 再起動のあと、ロック解除の前でも動く -->
        <receiver
            android:name=".WakeReceiver"
            android:directBootAware="true"
            android:exported="false">
            <intent-filter>
                <action android:name="android.intent.action.LOCKED_BOOT_COMPLETED" />
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
                <action android:name="android.intent.action.TIME_SET" />
                <action android:name="android.intent.action.TIMEZONE_CHANGED" />
            </intent-filter>
        </receiver>

        <service
            android:name=".WakeService"
            android:directBootAware="true"
            android:exported="false"
            android:foregroundServiceType="mediaPlayback" />

        <activity
            android:name=".WakeActivity"
            android:configChanges="orientation|screenSize|keyboard|keyboardHidden|smallestScreenSize|screenLayout|density"
            android:directBootAware="true"
            android:excludeFromRecents="true"
            android:exported="false"
            android:launchMode="singleInstance"
            android:taskAffinity=""
            android:theme="@style/WakeTheme" />
    </application>
</manifest>
""")

# ---------------------------------------------------------------- java
w(PKG_DIR + "/W.java", r"""package app.contodo;

import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;

import org.json.JSONObject;

import java.util.Locale;

final class W {
    private W() { }

    static SharedPreferences p(Context c) {
        return c.getSharedPreferences("c", Context.MODE_PRIVATE);
    }

    static JSONObject snap(Context c) {
        try {
            return new JSONObject(p(c).getString("snap", "{}"));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    static JSONObject theme(JSONObject snap) {
        JSONObject t = snap.optJSONObject("theme");
        return t != null ? t : new JSONObject();
    }

    static int parse(String s, int def) {
        try {
            if (s != null && s.trim().length() > 0) return Color.parseColor(s.trim());
        } catch (Exception e) {
            // 色として読めないときは既定の色を使う
        }
        return def;
    }

    static int col(JSONObject th, String key, int def) {
        return parse(th.optString(key, ""), def);
    }

    static String key(int y, int m, int d) {
        return String.format(Locale.US, "%04d-%02d-%02d", y, m, d);
    }

    // ウィジェットからアプリを開く。action はアプリ側の __conAction に渡る
    static PendingIntent open(Context c, String action, int requestCode) {
        Intent i = new Intent(c, MainActivity.class);
        i.putExtra("action", action);
        i.setData(Uri.parse("contodo://" + action));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        return PendingIntent.getActivity(c, requestCode, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    // タイマーの終了時刻を過ぎたら「おわり」の状態にする
    static void markFinished(Context c) {
        try {
            JSONObject o = snap(c);
            JSONObject t = o.optJSONObject("timer");
            if (t != null && t.optBoolean("running")) {
                t.put("running", false);
                t.put("finished", true);
                t.put("left", 0);
                p(c).edit().putString("snap", o.toString()).apply();
            }
        } catch (Exception e) {
            // 保存できなくても通知は出す
        }
    }
}
""")

w(PKG_DIR + "/Widgets.java", r"""package app.contodo;

import android.appwidget.AppWidgetManager;
import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;

import java.util.Calendar;

final class Widgets {
    static final String ACT_MIDNIGHT = "app.contodo.MIDNIGHT";

    private Widgets() { }

    // 日付が変わった直後に、ウィジェットを描き直す（30分ごとの自動更新だけだと、朝まで前の日のまま残ることがある）
    static void armMidnight(Context c) {
        try {
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            Calendar t = Calendar.getInstance();
            t.add(Calendar.DAY_OF_MONTH, 1);
            t.set(Calendar.HOUR_OF_DAY, 0);
            t.set(Calendar.MINUTE, 0);
            t.set(Calendar.SECOND, 10);
            t.set(Calendar.MILLISECOND, 0);
            Intent i = new Intent(c, BootReceiver.class);
            i.setAction(ACT_MIDNIGHT);
            PendingIntent pi = PendingIntent.getBroadcast(c, 900, i,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t.getTimeInMillis(), pi);
        } catch (Exception e) {
            // 予約できなくても、日付変更の通知と30分ごとの更新で追いつく
        }
    }

    static void updateAll(Context c) {
        armMidnight(c);
        try {
            AppWidgetManager m = AppWidgetManager.getInstance(c);
            int[] cal = m.getAppWidgetIds(new ComponentName(c, CalendarWidget.class));
            if (cal.length > 0) CalendarWidget.render(c, m, cal);
            int[] pomo = m.getAppWidgetIds(new ComponentName(c, PomodoroWidget.class));
            if (pomo.length > 0) PomodoroWidget.render(c, m, pomo);
            int[] day = m.getAppWidgetIds(new ComponentName(c, DayWidget.class));
            if (day.length > 0) DayWidget.render(c, m, day);
            int[] tl = m.getAppWidgetIds(new ComponentName(c, TimelineWidget.class));
            if (tl.length > 0) TimelineWidget.render(c, m, tl);
            int[] tasks = m.getAppWidgetIds(new ComponentName(c, TasksWidget.class));
            if (tasks.length > 0) TasksWidget.render(c, m, tasks);
            int[] focus = m.getAppWidgetIds(new ComponentName(c, FocusWidget.class));
            if (focus.length > 0) FocusWidget.render(c, m, focus);
            int[] money = m.getAppWidgetIds(new ComponentName(c, MoneyWidget.class));
            if (money.length > 0) MoneyWidget.render(c, m, money);
            int[] detox = m.getAppWidgetIds(new ComponentName(c, DetoxWidget.class));
            if (detox.length > 0) DetoxWidget.render(c, m, detox);
        } catch (Exception e) {
            // ウィジェットの更新に失敗してもアプリは止めない
        }
    }
}
""")

w(PKG_DIR + "/Notifier.java", r"""package app.contodo;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;

final class Notifier {
    static final String CHANNEL = "timer_v1";
    static final int ID = 1;
    private static final long[] PATTERN = {0, 260, 120, 260, 120, 520};

    private Notifier() { }

    static void show(Context c, String phase) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(CHANNEL, "タイマー", NotificationManager.IMPORTANCE_HIGH);
            ch.enableVibration(true);
            ch.setVibrationPattern(PATTERN);
            nm.createNotificationChannel(ch);
        }
        String title;
        String body;
        if ("short".equals(phase) || "long".equals(phase)) {
            title = "休憩おわり";
            body = "次の一歩へ戻りましょう。";
        } else if ("quick".equals(phase)) {
            title = "5分できました";
            body = "続けるなら、もう一度はじめましょう。";
        } else {
            title = "集中おわり";
            body = "少し休みましょう。";
        }
        Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(c, CHANNEL)
                : new Notification.Builder(c);
        b.setSmallIcon(R.drawable.ic_notify)
                .setContentTitle(title)
                .setContentText(body)
                .setAutoCancel(true)
                .setContentIntent(W.open(c, "timer", 7));
        if (Build.VERSION.SDK_INT < 26) {
            b.setPriority(Notification.PRIORITY_HIGH)
                    .setVibrate(PATTERN)
                    .setDefaults(Notification.DEFAULT_SOUND);
        }
        nm.notify(ID, b.build());
    }

    // ---- デジタルデトックスのお知らせ ----
    static final String CH_DETOX = "detox_v1";
    static final int ID_USAGE = 2;
    static final int ID_BED = 3;
    static final int ID_DETOX_END = 4;

    private static void post(Context c, int id, String channel, String name, int importance, boolean vib,
                             String title, String body, String action, int rc) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(channel, name, importance);
            if (vib) {
                ch.enableVibration(true);
                ch.setVibrationPattern(PATTERN);
            }
            nm.createNotificationChannel(ch);
        }
        Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(c, channel)
                : new Notification.Builder(c);
        b.setSmallIcon(R.drawable.ic_notify)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setAutoCancel(true)
                .setContentIntent(W.open(c, action, rc));
        if (Build.VERSION.SDK_INT < 26) {
            b.setPriority(importance >= NotificationManager.IMPORTANCE_HIGH ? Notification.PRIORITY_HIGH : Notification.PRIORITY_DEFAULT);
            if (vib) b.setVibrate(PATTERN);
        }
        nm.notify(id, b.build());
    }

    // level 1 = 目標の8割、2 = 目標に到達
    static void showUsage(Context c, int level, long min, long goal) {
        String now = Usage.dur(min) + "（目標 " + Usage.dur(goal) + "）";
        if (level >= 2) {
            post(c, ID_USAGE, CH_DETOX, "画面時間のお知らせ", NotificationManager.IMPORTANCE_DEFAULT, false,
                    "今日の画面時間が目標に届きました", now + "。ここで一度、スマホを置いて休みましょう。", "usage", 61);
        } else {
            post(c, ID_USAGE, CH_DETOX, "画面時間のお知らせ", NotificationManager.IMPORTANCE_DEFAULT, false,
                    "画面時間が目標に近づいています", "今日は " + now + "。そろそろ、いったん置きませんか。", "usage", 61);
        }
    }

    static void showBedtime(Context c) {
        post(c, ID_BED, CH_DETOX, "画面時間のお知らせ", NotificationManager.IMPORTANCE_DEFAULT, false,
                "そろそろスマホを置く時間です", "充電器につないで、枕元から離しましょう。「置く」を始めると、時間を計れます。", "detox", 62);
    }

    static void showDetoxEnd(Context c, int min) {
        post(c, ID_DETOX_END, CHANNEL, "タイマー", NotificationManager.IMPORTANCE_HIGH, true,
                "置けました", (min > 0 ? min + "分、" : "") + "スマホから離れられました。", "detox", 63);
    }

    // 予定・シフトの始まりと終わり。押すと今日の時間割を開く
    static final String CH_EVENT = "events_v1";
    static void showEvent(Context c, int id, String title, String body) {
        post(c, 1000 + id, CH_EVENT, "予定の始まりと終わり", NotificationManager.IMPORTANCE_HIGH, true,
                title, body, "day", 64);
    }
}
""")

w(PKG_DIR + "/TimerAlarm.java", r"""package app.contodo;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import org.json.JSONObject;

final class TimerAlarm {
    private TimerAlarm() { }

    // アプリから届いたタイマーの状態に合わせて、終了時刻のアラームを付け替える
    static void sync(Context c, String json) {
        try {
            JSONObject t = new JSONObject(json).optJSONObject("timer");
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            Intent i = new Intent(c, AlarmReceiver.class);
            i.putExtra("phase", t != null ? t.optString("phase", "focus") : "focus");
            PendingIntent pi = PendingIntent.getBroadcast(c, 100, i,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            long endAt = t != null ? t.optLong("endAt", 0) : 0;
            if (t != null && t.optBoolean("running") && endAt > System.currentTimeMillis()) {
                try {
                    if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) {
                        am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, endAt, pi);
                    } else {
                        am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, endAt, pi);
                    }
                } catch (SecurityException e) {
                    am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, endAt, pi);
                }
            } else {
                am.cancel(pi);
            }
        } catch (Exception e) {
            // アラームを付けられなくても、アプリの中のタイマーは動く
        }
    }
}
""")

w(PKG_DIR + "/AlarmReceiver.java", r"""package app.contodo;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class AlarmReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        String phase = i.getStringExtra("phase");
        W.markFinished(c);
        // アプリを開いている間は、アプリ自身が音と振動で知らせる
        if (!MainActivity.foreground) Notifier.show(c, phase);
        Widgets.updateAll(c);
    }
}
""")

w(PKG_DIR + "/MainActivity.java", r"""package app.contodo;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationManager;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {
    static final String BASE = "https://aji-daze.github.io/chakushu/";
    static final int REQ_FILE = 1;
    static final int REQ_SAVE = 2;
    static final int REQ_NOTIF = 3;
    static final int REQ_CAM = 4;
    static final int REQ_PICK = 5;
    static final int REQ_SYNC_NEW = 6;
    static final int REQ_SYNC_OPEN = 7;
    static volatile boolean foreground = false;
    private Uri camUri;

    private WebView web;
    private ValueCallback<Uri[]> chooser;
    private String pendingContent;
    private long lastCacheTry = 0;

    // タブレットかどうか。設定値（smallestScreenWidthDp）はシステムバーの分だけ小さく出て、
    // 8インチ級のタブレットがスマホ扱いになるため、画面そのものの大きさで判断する
    private boolean isTablet() {
        try {
            android.util.DisplayMetrics m = new android.util.DisplayMetrics();
            getWindowManager().getDefaultDisplay().getRealMetrics(m);
            float minDp = Math.min(m.widthPixels, m.heightPixels) / m.density;
            double wi = m.widthPixels / (double) m.xdpi, hi = m.heightPixels / (double) m.ydpi;
            double diag = Math.sqrt(wi * wi + hi * hi);
            return minDp >= 500 || diag >= 7.0;
        } catch (Exception e) {
            return getResources().getConfiguration().smallestScreenWidthDp >= 600;
        }
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        // スマホは縦向き固定。タブレットは向きを固定せず、画面いっぱいに使う
        if (!isTablet()) setRequestedOrientation(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);
        int bar = W.parse(W.p(this).getString("bar", ""), 0xFFF5F6F5);
        web = new WebView(this);
        web.setBackgroundColor(bar);
        setContentView(web);
        applyBars(bar);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setSupportZoom(false);
        s.setTextZoom(100);
        // 色の切り替えはアプリ側（ConTodoのテーマ）に任せ、WebViewの自動ダーク化は使わない
        if (Build.VERSION.SDK_INT >= 29) s.setForceDark(WebSettings.FORCE_DARK_OFF);
        WebView.setWebContentsDebuggingEnabled(true);

        web.addJavascriptInterface(new Bridge(), "ConTodoNative");
        // DESK（/kb-cso/desk/）も同じ WebView で開く。DESK はこの名前で1日の要約を渡してくる
        web.addJavascriptInterface(new DeskBridge(), "DeskAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("aji-daze.github.io".equals(u.getHost())) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (ActivityNotFoundException e) {
                    // 開けるアプリがなければ何もしない
                }
                return true;
            }

            // 電波がないとき：まず端末に残っている版で開き直し、それも無ければ案内を出す
            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, android.webkit.WebResourceError err) {
                if (!r.isForMainFrame()) return;
                String url = r.getUrl().toString();
                long now = System.currentTimeMillis();
                if (now - lastCacheTry > 10000) {
                    lastCacheTry = now;
                    v.getSettings().setCacheMode(WebSettings.LOAD_CACHE_ELSE_NETWORK);
                    v.loadUrl(url);
                    return;
                }
                v.loadDataWithBaseURL(null,
                        "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                        + "<body style='font-family:sans-serif;padding:40px 28px;color:#333;background:#f5f6f5;line-height:1.8'>"
                        + "<h3 style='font-weight:500'>オフラインです</h3>"
                        + "<p>一度インターネットにつながった状態で開くと、次からは電波がなくても使えます。</p>"
                        + "<p><a href='" + BASE + "' style='color:#5a4a6e'>もう一度読み込む</a></p></body></html>",
                        "text/html", "utf-8", null);
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                // 次の読み込みはいつもどおりネットを先に見る（更新を受け取るため）
                v.getSettings().setCacheMode(WebSettings.LOAD_DEFAULT);
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (chooser != null) chooser.onReceiveValue(null);
                chooser = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                try {
                    startActivityForResult(Intent.createChooser(i, "バックアップを選ぶ"), REQ_FILE);
                } catch (Exception e) {
                    chooser = null;
                    return false;
                }
                return true;
            }
        });

        // プロセス破棄からの復帰（b != null）では、起動時の action を再実行しない
        String action = b == null ? clean(getIntent().getStringExtra("action")) : "";
        web.loadUrl(BASE + (action.isEmpty() ? "" : "?action=" + action));

        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);
        }
        handleSelftest(getIntent());
    }

    // 動作確認用（エミュレータの自動試験だけが使う）。extra「selftest」付きで起動されたときだけ働く
    private void handleSelftest(Intent i) {
        if (i == null || !i.hasExtra("selftest")) return;
        final Context ctx = getApplicationContext();
        final String what = String.valueOf(i.getStringExtra("selftest"));
        new Thread(new Runnable() {
            @Override
            public void run() {
                if (what.startsWith("wake")) Selftest.wake(ctx, what);
                else Selftest.run(ctx);
            }
        }).start();
    }

    static String clean(String a) {
        return a == null ? "" : a.replaceAll("[^a-z0-9]", "");
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        handleSelftest(i);
        String a = clean(i.getStringExtra("action"));
        if (!a.isEmpty() && web != null) {
            String u = web.getUrl();
            // DESK を開いているときは ConTodo に戻してから操作する
            if (u == null || !u.startsWith(BASE)) web.loadUrl(BASE + "?action=" + a);
            else web.evaluateJavascript("window.__conAction&&window.__conAction('" + a + "')", null);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        foreground = true;
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) {
            nm.cancel(Notifier.ID);
            nm.cancel(Notifier.ID_USAGE);
            nm.cancel(Notifier.ID_BED);
            nm.cancel(Notifier.ID_DETOX_END);
        }
        // 通知を切っていて止める画面が出なかったときも、アプリを開けば止められる
        if (WakeService.ringing) startActivity(new Intent(this, WakeActivity.class));
    }

    @Override
    protected void onPause() {
        foreground = false;
        super.onPause();
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else moveTaskToBack(true);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == REQ_FILE) {
            if (chooser != null) {
                chooser.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
                chooser = null;
            }
        } else if (req == REQ_SAVE) {
            if (res == RESULT_OK && data != null && data.getData() != null && pendingContent != null) {
                try {
                    OutputStream o = getContentResolver().openOutputStream(data.getData(), "w");
                    o.write(pendingContent.getBytes(StandardCharsets.UTF_8));
                    o.close();
                    Toast.makeText(this, "バックアップを保存しました", Toast.LENGTH_SHORT).show();
                } catch (Exception e) {
                    Toast.makeText(this, "保存できませんでした", Toast.LENGTH_LONG).show();
                }
            }
            pendingContent = null;
        } else if (req == REQ_CAM) {
            // カメラで撮ったレシート。読み取りのあと、撮った写真は消す（端末に残さない）
            String saved = W.p(this).getString("camUri", "");
            final Uri u = camUri != null ? camUri : (saved.isEmpty() ? null : Uri.parse(saved));
            camUri = null;
            W.p(this).edit().remove("camUri").apply();
            if (u == null) return;
            if (res == RESULT_OK) {
                js("window.__receiptStatus&&window.__receiptStatus('reading')");
                Scan.fromUri(this, u, new Scan.Done() {
                    @Override
                    public void on(String json) {
                        deliver(json);
                        try {
                            getContentResolver().delete(u, null, null);
                        } catch (Exception e) {
                            // 消せなくても、読み取りの結果には影響しない
                        }
                    }
                });
            } else {
                try {
                    getContentResolver().delete(u, null, null);   // 撮らなかったときは、用意した空の写真を消す
                } catch (Exception e) {
                    // 消せなくても問題ない
                }
            }
        } else if (req == REQ_SYNC_NEW || req == REQ_SYNC_OPEN) {
            // 同期に使う、Googleドライブ上のファイル。次回以降も使えるように、許可を覚えておく
            if (res == RESULT_OK && data != null && data.getData() != null) {
                Uri u = data.getData();
                try {
                    getContentResolver().takePersistableUriPermission(u,
                            Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
                } catch (Exception e) {
                    // 覚えられないファイルでも、今回の起動中は使える
                }
                String name = "同期ファイル";
                try (android.database.Cursor c = getContentResolver().query(u, null, null, null, null)) {
                    if (c != null && c.moveToFirst()) {
                        int ix = c.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME);
                        if (ix >= 0 && c.getString(ix) != null) name = c.getString(ix);
                    }
                } catch (Exception e) {
                    // 名前が取れなくても続ける
                }
                W.p(this).edit().putString("syncUri", u.toString()).putString("syncName", name).apply();
                js("window.__syncPicked&&window.__syncPicked(" + JSONObject.quote(name) + ")");
            }
        } else if (req == REQ_PICK) {
            if (res == RESULT_OK && data != null) {
                java.util.ArrayList<Uri> us = new java.util.ArrayList<>();
                if (data.getClipData() != null) {
                    for (int k = 0; k < data.getClipData().getItemCount() && k < 60; k++) {
                        Uri x = data.getClipData().getItemAt(k).getUri();
                        if (x != null) us.add(x);
                    }
                } else if (data.getData() != null) {
                    us.add(data.getData());
                }
                if (us.size() == 1) {
                    js("window.__receiptStatus&&window.__receiptStatus('reading')");
                    Scan.fromUriAuto(this, us.get(0), new Scan.Done() {
                        @Override
                        public void on(String json) {
                            deliver(json);
                        }
                    });
                } else if (us.size() > 1) {
                    js("window.__receiptBatch&&window.__receiptBatch('start'," + us.size() + ",null)");
                    scanNext(us, 0);
                }
            }
        }
    }

    // 選んだ写真を1枚ずつ読み取り、できたものから順にページへ渡す（終わりは 'end'）
    private void scanNext(final java.util.ArrayList<Uri> us, final int i) {
        final int n = us.size();
        if (i >= n) {
            js("window.__receiptBatch&&window.__receiptBatch('end'," + n + ",null)");
            return;
        }
        js("window.__receiptBatch&&window.__receiptBatch('progress'," + (i + 1) + "," + n + ")");
        Scan.fromUriAuto(this, us.get(i), new Scan.Done() {
            @Override
            public void on(String json) {
                js("window.__receiptBatch&&window.__receiptBatch('item'," + i + "," + JSONObject.quote(json) + ")");
                scanNext(us, i + 1);
            }
        });
    }

    // ページの JavaScript を実行する（どのスレッドからでも呼べる）
    void js(final String code) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (web != null) web.evaluateJavascript(code, null);
            }
        });
    }

    // レシートの読み取り結果をページへ渡す
    void deliver(String json) {
        js("window.__receiptScanned&&window.__receiptScanned(" + JSONObject.quote(json) + ")");
    }

    // レシートを撮る（camera）か、写真から選ぶ（pick）。カメラが使えないときは写真から選ぶ
    void startScan(String mode) {
        if ("camera".equals(mode) && Build.VERSION.SDK_INT >= 29) {
            Uri u = null;
            try {
                android.content.ContentValues cv = new android.content.ContentValues();
                cv.put(android.provider.MediaStore.Images.Media.DISPLAY_NAME, "contodo-receipt-" + System.currentTimeMillis() + ".jpg");
                cv.put(android.provider.MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
                cv.put(android.provider.MediaStore.Images.Media.RELATIVE_PATH, "Pictures/ConTodo");
                u = getContentResolver().insert(android.provider.MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cv);
                if (u != null) {
                    camUri = u;
                    W.p(this).edit().putString("camUri", u.toString()).apply();
                    Intent i = new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE);
                    i.putExtra(android.provider.MediaStore.EXTRA_OUTPUT, u);
                    i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivityForResult(i, REQ_CAM);
                    return;
                }
            } catch (Exception e) {
                if (u != null) {
                    try {
                        getContentResolver().delete(u, null, null);
                    } catch (Exception e2) {
                        // 後始末できなくても先へ進む
                    }
                }
                camUri = null;
            }
        }
        try {
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("image/*");
            i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);   // 複数枚をまとめて選べる
            startActivityForResult(Intent.createChooser(i, "レシートの写真を選ぶ（複数選べます）"), REQ_PICK);
        } catch (Exception e) {
            deliver(Scan.fail("写真を選ぶ画面を開けませんでした。"));
        }
    }

    private boolean immersiveOn = false;
    static final int IMMERSIVE = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE;

    void applyImmersive() {
        try {
            View d = getWindow().getDecorView();
            int f = d.getSystemUiVisibility();
            d.setSystemUiVisibility(immersiveOn ? (f | IMMERSIVE) : (f & ~IMMERSIVE));
        } catch (Exception e) {
            // 隠せない端末ではバーを出したまま
        }
    }

    // ほかのアプリから戻ったとき、全画面が解けていればかけ直す
    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus && immersiveOn) applyImmersive();
    }

    // ステータスバーとナビゲーションバーを、アプリのテーマの色に合わせる
    void applyBars(int c) {
        try {
            getWindow().setStatusBarColor(c);
            getWindow().setNavigationBarColor(c);
            boolean light = (Color.red(c) * 299 + Color.green(c) * 587 + Color.blue(c) * 114) / 1000 > 150;
            View d = getWindow().getDecorView();
            int f = d.getSystemUiVisibility();
            int mask = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            if (Build.VERSION.SDK_INT >= 26) mask |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            d.setSystemUiVisibility(light ? (f | mask) : (f & ~mask));
            if (web != null) web.setBackgroundColor(c);
        } catch (Exception e) {
            // 色の反映に失敗しても動作には影響しない
        }
    }

    // ページ（ConTodo）から呼ばれる窓口。window.ConTodoNative として見える
    class Bridge {
        @JavascriptInterface
        public void update(String json) {
            android.content.SharedPreferences.Editor ed = W.p(MainActivity.this).edit().putString("snap", json);
            try {
                JSONObject d = new JSONObject(json).optJSONObject("desk");
                if (d != null) ed.putString("desk", d.toString());
            } catch (Exception e) {
                // 要約が読めなくても、ほかのウィジェットは更新する
            }
            ed.apply();
            TimerAlarm.sync(MainActivity.this, json);
            Widgets.updateAll(MainActivity.this);
        }

        @JavascriptInterface
        public void saveFile(final String name, final String mime, final String content) {
            startSave(name, mime, content);
        }

        @JavascriptInterface
        public void vibrate(String csv) {
            try {
                String[] parts = csv.split(",");
                long[] pattern = new long[parts.length + 1];
                pattern[0] = 0;
                for (int k = 0; k < parts.length; k++) pattern[k + 1] = Long.parseLong(parts[k].trim());
                Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                if (v == null) return;
                if (Build.VERSION.SDK_INT >= 26) v.vibrate(VibrationEffect.createWaveform(pattern, -1));
                else v.vibrate(pattern, -1);
            } catch (Exception e) {
                // 振動できない端末では何もしない
            }
        }

        @JavascriptInterface
        public void setBars(String hex) {
            final int c = W.parse(hex, 0xFFF5F6F5);
            W.p(MainActivity.this).edit().putString("bar", hex).apply();
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    applyBars(c);
                }
            });
        }

        // DESK を横に置いて使う間、画面を消さない
        @JavascriptInterface
        public void keepScreen(final boolean on) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (on) getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                    else getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
            });
        }

        // DESK の全画面：時計・電池のバーと下のバーを隠す（端から引き出すと一時的に出る）
        @JavascriptInterface
        public void immersive(final boolean on) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    immersiveOn = on;
                    applyImmersive();
                }
            });
        }

        @JavascriptInterface
        public void saveBackup(final String name, final String json) {
            startSave(name, "application/json", json);
        }

        // ---- Googleドライブのファイルで、他の端末と同期する ----
        @JavascriptInterface
        public void syncPick(final String mode) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        boolean create = "new".equals(mode);
                        Intent i = new Intent(create ? Intent.ACTION_CREATE_DOCUMENT : Intent.ACTION_OPEN_DOCUMENT);
                        i.addCategory(Intent.CATEGORY_OPENABLE);
                        i.setType(create ? "application/json" : "*/*");
                        if (create) i.putExtra(Intent.EXTRA_TITLE, "ConTodo-sync.json");
                        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                                | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
                        startActivityForResult(i, create ? REQ_SYNC_NEW : REQ_SYNC_OPEN);
                    } catch (Exception e) {
                        Toast.makeText(MainActivity.this, "ファイルを選ぶ画面を開けませんでした", Toast.LENGTH_LONG).show();
                    }
                }
            });
        }

        @JavascriptInterface
        public void syncRead(final int id) {
            new Thread(new Runnable() {
                @Override
                public void run() {
                    boolean ok = false;
                    String out;
                    try {
                        String s = W.p(MainActivity.this).getString("syncUri", "");
                        if (s.isEmpty()) throw new Exception("同期するファイルが選ばれていません");
                        java.io.InputStream in = getContentResolver().openInputStream(Uri.parse(s));
                        if (in == null) throw new Exception("ファイルを開けませんでした");
                        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                        byte[] buf = new byte[8192];
                        int n;
                        while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                        in.close();
                        out = new String(bo.toByteArray(), StandardCharsets.UTF_8);
                        ok = true;
                    } catch (Exception e) {
                        out = String.valueOf(e.getMessage());
                    }
                    js("window.__syncDone&&window.__syncDone(" + id + "," + ok + "," + JSONObject.quote(out) + ")");
                }
            }).start();
        }

        @JavascriptInterface
        public void syncWrite(final int id, final String text) {
            new Thread(new Runnable() {
                @Override
                public void run() {
                    boolean ok = false;
                    String out = "";
                    try {
                        String s = W.p(MainActivity.this).getString("syncUri", "");
                        if (s.isEmpty()) throw new Exception("同期するファイルが選ばれていません");
                        Uri u = Uri.parse(s);
                        OutputStream o;
                        try {
                            o = getContentResolver().openOutputStream(u, "wt");   // 中身を置き換える
                        } catch (Exception e) {
                            o = getContentResolver().openOutputStream(u, "w");
                        }
                        if (o == null) throw new Exception("ファイルに書けませんでした");
                        o.write(text.getBytes(StandardCharsets.UTF_8));
                        o.close();
                        ok = true;
                    } catch (Exception e) {
                        out = String.valueOf(e.getMessage());
                    }
                    js("window.__syncDone&&window.__syncDone(" + id + "," + ok + "," + JSONObject.quote(out) + ")");
                }
            }).start();
        }

        @JavascriptInterface
        public void syncClear() {
            W.p(MainActivity.this).edit().remove("syncUri").remove("syncName").apply();
        }

        // 診断用：読み取りデータを端末のクリップボードにコピーする（チャットに貼り付けて送れる）
        @JavascriptInterface
        public void copyText(final String text) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        android.content.ClipboardManager cm = (android.content.ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                        if (cm != null) cm.setPrimaryClip(android.content.ClipData.newPlainText("ConTodo", text));
                    } catch (Exception e) {
                        // コピーできなくても、アプリは止めない
                    }
                }
            });
        }

        // レシートを撮る（camera）／写真から選ぶ（pick）。結果は window.__receiptScanned に届く
        @JavascriptInterface
        public void scanReceipt(final String mode) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    startScan(mode);
                }
            });
        }

        // ---- デジタルデトックス ----
        @JavascriptInterface
        public boolean usageAccess() {
            return Usage.hasAccess(MainActivity.this);
        }

        // 端末の「使用状況へのアクセス」の設定画面を開く
        @JavascriptInterface
        public void usageOpenSettings() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        Intent i = new Intent(android.provider.Settings.ACTION_USAGE_ACCESS_SETTINGS);
                        if (Build.VERSION.SDK_INT >= 29) i.setData(Uri.parse("package:" + getPackageName()));
                        startActivity(i);
                    } catch (Exception e) {
                        try {
                            startActivity(new Intent(android.provider.Settings.ACTION_USAGE_ACCESS_SETTINGS));
                        } catch (Exception e2) {
                            Toast.makeText(MainActivity.this, "設定を開けませんでした。端末の設定から「使用状況へのアクセス」を開いてください", Toast.LENGTH_LONG).show();
                        }
                    }
                }
            });
        }

        @JavascriptInterface
        public String usageSummary() {
            try {
                return Usage.summary(MainActivity.this).toString();
            } catch (Throwable t) {
                android.util.Log.e("ConTodo", "usageSummary failed", t);
                return "{\"ok\":false}";
            }
        }

        @JavascriptInterface
        public int usagePickups(double from, double to) {
            return Usage.pickups(MainActivity.this, (long) from, (long) to);
        }

        @JavascriptInterface
        public void detoxStart(double endAt, double min) {
            Nudge.sessionStart(MainActivity.this, (long) endAt, (int) min);
        }

        @JavascriptInterface
        public void detoxCancel() {
            Nudge.sessionCancel(MainActivity.this);
        }

        // 予定・シフトの通知の予約（ページが次の2週間分を渡す）。空なら全部取り消す
        @JavascriptInterface
        public void remindConfig(String json) {
            Reminders.save(MainActivity.this, json);
            Reminders.armAll(MainActivity.this);
        }

        // ---- 目覚まし ----
        @JavascriptInterface
        public void alarmConfig(String json) {
            Wake.save(MainActivity.this, json);
        }

        @JavascriptInterface
        public String alarmStatus() {
            return Wake.status(MainActivity.this);
        }

        @JavascriptInterface
        public void alarmTest() {
            Wake.test(MainActivity.this);
        }

        // 鳴らない原因になる設定の画面を開く
        @JavascriptInterface
        public void alarmFix(final String what) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Uri pkg = Uri.parse("package:" + getPackageName());
                    Intent i;
                    if ("full".equals(what)) i = new Intent("android.settings.MANAGE_APP_USE_FULL_SCREEN_INTENT", pkg);
                    else if ("exact".equals(what)) i = new Intent("android.settings.REQUEST_SCHEDULE_EXACT_ALARM", pkg);
                    else if ("vol".equals(what)) i = new Intent(android.provider.Settings.ACTION_SOUND_SETTINGS);
                    else if (Build.VERSION.SDK_INT >= 26) {
                        i = new Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS);
                        i.putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, getPackageName());
                    } else i = new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, pkg);
                    try {
                        startActivity(i);
                    } catch (Exception e) {
                        try {
                            startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, pkg));
                        } catch (Exception e2) {
                            Toast.makeText(MainActivity.this, "設定を開けませんでした", Toast.LENGTH_LONG).show();
                        }
                    }
                }
            });
        }

        // 目標・お知らせの設定。変わるたびに予約を付け直す
        @JavascriptInterface
        public void detoxConfig(String json) {
            Nudge.saveConfig(MainActivity.this, json);
            Nudge.armAll(MainActivity.this);
            Widgets.updateAll(MainActivity.this);
        }
    }

    // 端末の「保存先を選ぶ」画面を開き、選ばれた場所に書き込む（onActivityResult で書く）
    void startSave(final String name, final String mime, final String content) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                pendingContent = content;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType(mime);
                i.putExtra(Intent.EXTRA_TITLE, name);
                try {
                    startActivityForResult(i, REQ_SAVE);
                } catch (Exception e) {
                    pendingContent = null;
                    Toast.makeText(MainActivity.this, "保存先を開けませんでした", Toast.LENGTH_LONG).show();
                }
            }
        });
    }

    // DESK の画面から呼ばれる窓口。window.DeskAndroid として見える
    class DeskBridge {
        @JavascriptInterface
        public void publish(String json) {
            W.p(MainActivity.this).edit().putString("desk", json).apply();
            Widgets.updateAll(MainActivity.this);
        }

        @JavascriptInterface
        public String version() {
            return "ConTodo " + Build.VERSION.SDK_INT;
        }
    }
}
""")

w(PKG_DIR + "/CalendarWidget.java", r"""package app.contodo;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.res.Resources;
import android.graphics.Color;
import android.graphics.Typeface;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.ForegroundColorSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.StyleSpan;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.Iterator;

public class CalendarWidget extends AppWidgetProvider {
    static final String ACT_PREV = "app.contodo.CAL_PREV";
    static final String ACT_NEXT = "app.contodo.CAL_NEXT";
    static final String ACT_HOME = "app.contodo.CAL_HOME";

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    @Override
    public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (ACT_PREV.equals(a) || ACT_NEXT.equals(a) || ACT_HOME.equals(a)) {
            int off = W.p(c).getInt("calOff", 0);
            if (ACT_PREV.equals(a)) off--;
            else if (ACT_NEXT.equals(a)) off++;
            else off = 0;
            off = Math.max(-12, Math.min(12, off));
            W.p(c).edit().putInt("calOff", off).apply();
            AppWidgetManager m = AppWidgetManager.getInstance(c);
            render(c, m, m.getAppWidgetIds(new ComponentName(c, CalendarWidget.class)));
            return;
        }
        super.onReceive(c, i);
    }

    private static PendingIntent broadcast(Context c, String action, int rc) {
        Intent i = new Intent(c, CalendarWidget.class);
        i.setAction(action);
        return PendingIntent.getBroadcast(c, rc, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void dot(SpannableStringBuilder sb, int color) {
        int a = sb.length();
        sb.append("●");
        sb.setSpan(new ForegroundColorSpan(color), a, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    // "10:00–16:00" → "10–16"、"10:30–16:00" → "10:30–16"
    static String shortRange(String r) {
        String[] p = r.split("–");
        if (p.length != 2) return r;
        return shortTime(p[0]) + "–" + shortTime(p[1]);
    }

    private static String shortTime(String t) {
        t = t.trim();
        return t.endsWith(":00") ? t.substring(0, t.length() - 3) : t;
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        m.updateAppWidget(ids, build(c));
    }

    // ウィジェットの中身を作る（動作確認では、これを画像にして見た目を確かめる）
    static RemoteViews build(Context c) {
        JSONObject snap = W.snap(c);
        JSONObject th = W.theme(snap);
        int bg = W.col(th, "bg", 0xFFF5F6F5);
        int ink = W.col(th, "ink", 0xFF1D2120);
        int ink2 = W.col(th, "ink2", 0xFF6B716E);
        int ink3 = W.col(th, "ink3", 0xFFA2A7A4);
        int accent = W.col(th, "accent", 0xFF2F4B6E);
        int sun = W.col(th, "sun", 0xFFA5473A);
        int sat = W.col(th, "sat", 0xFF2F4B6E);
        JSONObject days = snap.optJSONObject("days");

        JSONObject hol = snap.optJSONObject("hol");   // 祝日（ConTodo が日本の祝日を計算して渡す）
        Calendar now = Calendar.getInstance();
        String todayKey = W.key(now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, now.get(Calendar.DAY_OF_MONTH));
        // 月を送ったままでも、日付が変わったら今月に戻す
        int off = W.p(c).getInt("calOff", 0);
        if (!todayKey.equals(W.p(c).getString("calDay", ""))) {
            off = 0;
            W.p(c).edit().putString("calDay", todayKey).putInt("calOff", 0).apply();
        }
        Calendar first = Calendar.getInstance();
        first.set(Calendar.DAY_OF_MONTH, 1);
        first.set(Calendar.HOUR_OF_DAY, 12);
        first.add(Calendar.MONTH, off);
        int y = first.get(Calendar.YEAR);
        int mo = first.get(Calendar.MONTH) + 1;
        int startDow = first.get(Calendar.DAY_OF_WEEK) - 1;

        Resources res = c.getResources();
        String pkg = c.getPackageName();
        RemoteViews v = new RemoteViews(pkg, R.layout.widget_calendar);
        v.setInt(R.id.bg, "setColorFilter", bg);

        v.setTextViewText(R.id.cal_title, y + "年" + mo + "月");
        v.setTextColor(R.id.cal_title, ink);
        v.setTextColor(R.id.cal_prev, ink2);
        v.setTextColor(R.id.cal_next, ink2);
        v.setOnClickPendingIntent(R.id.cal_prev, broadcast(c, ACT_PREV, 11));
        v.setOnClickPendingIntent(R.id.cal_next, broadcast(c, ACT_NEXT, 12));
        v.setOnClickPendingIntent(R.id.cal_title, off != 0 ? broadcast(c, ACT_HOME, 13) : W.open(c, "cal", 14));
        v.setOnClickPendingIntent(R.id.root, W.open(c, "cal", 15));

        for (int i = 0; i < 7; i++) {
            int id = res.getIdentifier("wk" + i, "id", pkg);
            v.setTextColor(id, i == 0 ? sun : (i == 6 ? sat : ink3));
        }

        for (int r = 0; r < 6; r++) {
            for (int cc = 0; cc < 7; cc++) {
                int idx = r * 7 + cc;
                Calendar d = (Calendar) first.clone();
                d.add(Calendar.DAY_OF_MONTH, idx - startDow);
                boolean out = d.get(Calendar.MONTH) + 1 != mo;
                String key = W.key(d.get(Calendar.YEAR), d.get(Calendar.MONTH) + 1, d.get(Calendar.DAY_OF_MONTH));
                boolean isToday = key.equals(todayKey);

                // シフトの日は、時間（10–16）を出して見分けられるようにする。予定は小さな点
                JSONObject info = (!out && days != null) ? days.optJSONObject(key) : null;
                String shiftLabel = null;
                int shiftColor = 0;
                int shiftCount = 0;
                int eventCount = 0;
                int eventColor = 0;   // 予定に色が付いていれば、点をその色にする
                JSONArray dl = info != null ? info.optJSONArray("l") : null;
                if (dl != null) {
                    for (int k = 0; k < dl.length(); k++) {
                        JSONArray it = dl.optJSONArray(k);
                        if (it == null) continue;
                        String col = it.optString(2, "");
                        if (col.length() > 0) {
                            shiftCount++;
                            if (shiftLabel == null) {
                                shiftLabel = shortRange(it.optString(0));
                                shiftColor = W.parse(col, accent);
                            }
                        } else {
                            eventCount++;
                            String ec = it.optString(3, "");
                            if (eventColor == 0 && ec.length() > 0) eventColor = W.parse(ec, ink2);
                        }
                    }
                }

                SpannableStringBuilder sb = new SpannableStringBuilder(String.valueOf(d.get(Calendar.DAY_OF_MONTH)));
                sb.append("\n");
                int s0 = sb.length();
                if (shiftLabel != null) {
                    int a = sb.length();
                    sb.append(shiftLabel).append(shiftCount > 1 ? "+" : "");
                    sb.setSpan(new StyleSpan(Typeface.BOLD), a, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    sb.setSpan(new ForegroundColorSpan(isToday ? bg : ink), a, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    if (eventCount > 0) dot(sb, isToday ? bg : (eventColor != 0 ? eventColor : ink2));
                } else if (eventCount > 0) {
                    dot(sb, isToday ? bg : (eventColor != 0 ? eventColor : ink2));
                } else {
                    sb.append(" ");
                }
                sb.setSpan(new RelativeSizeSpan(0.72f), s0, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);

                int cid = res.getIdentifier("c" + r + cc, "id", pkg);
                v.setTextViewText(cid, sb);
                boolean isHol = hol != null && hol.has(key);
                int color = out ? ink3 : ((cc == 0 || isHol) ? sun : (cc == 6 ? sat : ink));
                // 背景は毎回すべてのマスに指定する（指定しないと、前に塗った色がほかのマスに残る）
                int cellBg = Color.TRANSPARENT;
                if (isToday) {
                    cellBg = accent;
                    color = bg;
                } else if (shiftLabel != null) {
                    cellBg = (shiftColor & 0x00FFFFFF) | 0x38000000;   // シフトの色を、うすく敷く
                }
                v.setInt(cid, "setBackgroundColor", cellBg);
                v.setTextColor(cid, color);
            }
        }

        // 今日の予定・シフト
        SpannableStringBuilder list = new SpannableStringBuilder();
        JSONObject td = days != null ? days.optJSONObject(todayKey) : null;
        JSONArray items = td != null ? td.optJSONArray("l") : null;
        String holToday = hol != null ? hol.optString(todayKey, "") : "";
        if (holToday.length() > 0) {
            list.append("祝日　" + holToday + "\n");
            list.setSpan(new ForegroundColorSpan(sun), 0, list.length() - 1, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        if (items != null && items.length() > 0) {
            int n = Math.min(holToday.length() > 0 ? 2 : 3, items.length());
            for (int k = 0; k < n; k++) {
                JSONArray it = items.optJSONArray(k);
                if (it == null) continue;
                int a = list.length();
                list.append("● ");
                String lc = it.optString(2, "");
                if (lc.length() == 0) lc = it.optString(3, "");
                list.setSpan(new ForegroundColorSpan(W.parse(lc, ink2)), a, a + 1, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                list.append(it.optString(0)).append("  ").append(it.optString(1));
                if (k < n - 1) list.append("\n");
            }
            if (items.length() > n) list.append("\n他 " + (items.length() - n) + " 件");
        } else {
            list.append("今日の予定はありません");
            // 今日がなければ、いちばん近い次の予定・シフトを出す
            String nk = null;
            if (days != null) {
                Iterator<String> keys = days.keys();
                while (keys.hasNext()) {
                    String k2 = keys.next();
                    if (k2.compareTo(todayKey) <= 0 || (nk != null && k2.compareTo(nk) >= 0)) continue;
                    JSONObject dd = days.optJSONObject(k2);
                    JSONArray l2 = dd != null ? dd.optJSONArray("l") : null;
                    if (l2 != null && l2.length() > 0) nk = k2;
                }
            }
            if (nk != null) {
                JSONArray first2 = days.optJSONObject(nk).optJSONArray("l").optJSONArray(0);
                String[] pr = nk.split("-");
                Calendar nc = Calendar.getInstance();
                nc.set(Integer.parseInt(pr[0]), Integer.parseInt(pr[1]) - 1, Integer.parseInt(pr[2]));
                int a = list.length();
                list.append("\n次：" + Integer.parseInt(pr[1]) + "/" + Integer.parseInt(pr[2])
                        + "（" + "日月火水木金土".charAt(nc.get(Calendar.DAY_OF_WEEK) - 1) + "）"
                        + (first2 != null ? first2.optString(0) + "  " + first2.optString(1) : ""));
                list.setSpan(new ForegroundColorSpan(ink2), a, list.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
        }
        v.setTextViewText(R.id.cal_list, list);
        v.setTextColor(R.id.cal_list, ink);

        return v;
    }
}
""")

w(PKG_DIR + "/PomodoroWidget.java", r"""package app.contodo;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.os.SystemClock;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

import java.util.Calendar;
import java.util.Locale;

public class PomodoroWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject snap = W.snap(c);
        JSONObject th = W.theme(snap);
        int bg = W.col(th, "bg", 0xFFF5F6F5);
        int ink = W.col(th, "ink", 0xFF1D2120);
        int ink2 = W.col(th, "ink2", 0xFF6B716E);
        int ink3 = W.col(th, "ink3", 0xFFA2A7A4);
        int accent = W.col(th, "accent", 0xFF2F4B6E);
        int rest = W.col(th, "rest", 0xFF557F6A);

        JSONObject t = snap.optJSONObject("timer");
        boolean has = t != null;
        String phase = has ? t.optString("phase", "focus") : "focus";
        boolean isBreak = "short".equals(phase) || "long".equals(phase);
        boolean running = has && t.optBoolean("running");
        boolean finished = has && t.optBoolean("finished");
        long endAt = has ? t.optLong("endAt", 0) : 0;
        long now = System.currentTimeMillis();
        if (running && endAt <= now) {
            running = false;
            finished = true;
        }
        int leftSec = has ? t.optInt("left", 1500) : 1500;
        if (finished) leftSec = 0;
        String label = finished ? "おわり" : (has ? t.optString("label", "集中") : "集中");

        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_pomo);
        v.setInt(R.id.bg, "setColorFilter", bg);

        v.setTextViewText(R.id.pomo_phase, label);
        v.setTextColor(R.id.pomo_phase, isBreak ? rest : accent);

        if (running) {
            v.setViewVisibility(R.id.pomo_chrono, View.VISIBLE);
            v.setViewVisibility(R.id.pomo_time, View.GONE);
            long base = SystemClock.elapsedRealtime() + (endAt - now);
            v.setChronometer(R.id.pomo_chrono, base, null, true);
            v.setChronometerCountDown(R.id.pomo_chrono, true);
            v.setTextColor(R.id.pomo_chrono, ink);
        } else {
            v.setViewVisibility(R.id.pomo_chrono, View.GONE);
            v.setViewVisibility(R.id.pomo_time, View.VISIBLE);
            v.setTextViewText(R.id.pomo_time, String.format(Locale.US, "%02d:%02d", leftSec / 60, leftSec % 60));
            v.setTextColor(R.id.pomo_time, ink);
        }

        Calendar cal = Calendar.getInstance();
        String todayKey = W.key(cal.get(Calendar.YEAR), cal.get(Calendar.MONTH) + 1, cal.get(Calendar.DAY_OF_MONTH));
        JSONObject td = snap.optJSONObject("today");
        int pomos = 0;
        int min = 0;
        if (td != null && todayKey.equals(snap.optString("todayKey"))) {
            pomos = td.optInt("pomos");
            min = td.optInt("min");
        }
        v.setTextViewText(R.id.pomo_sub, "今日 " + pomos + "回・" + min + "分");
        v.setTextColor(R.id.pomo_sub, ink2);

        int every = has ? Math.max(1, Math.min(8, t.optInt("every", 4))) : 4;
        int round = has ? t.optInt("round", 0) : 0;
        if ("long".equals(phase)) round = every;
        StringBuilder dots = new StringBuilder();
        for (int k = 0; k < every; k++) {
            if (k > 0) dots.append(' ');
            dots.append(k < round ? "●" : "○");
        }
        v.setTextViewText(R.id.pomo_dots, dots.toString());
        v.setTextColor(R.id.pomo_dots, ink3);

        boolean open = running || finished;
        v.setInt(R.id.pomo_btnbg, "setColorFilter", ink);
        v.setTextViewText(R.id.pomo_btn, open ? "開く" : "▶ 始める");
        v.setTextColor(R.id.pomo_btn, bg);
        v.setOnClickPendingIntent(R.id.pomo_btnbox, W.open(c, open ? "timer" : "start", 21));
        v.setOnClickPendingIntent(R.id.root, W.open(c, "timer", 22));

        m.updateAppWidget(ids, v);
    }
}
""")

# DESK から移したウィジェット（今日の流れ・やること・集中）と、家計簿のウィジェット。
# どれも同じ骨組み（widget_card）を使い、見出し・大きな数字・本文・下の一行を出し分ける。
w(PKG_DIR + "/Card.java", r"""package app.contodo;

import android.content.Context;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.ForegroundColorSpan;
import android.text.style.RelativeSizeSpan;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

import java.util.Calendar;
import java.util.Locale;

final class Card {
    // DESK の半透明ウィジェットの色。壁紙が透ける前提で、白と1色だけに絞る
    static final int TEXT = 0xFFF3F3F5;
    static final int SUB = 0xA6F3F3F5;
    static final int FAINT = 0x66F3F3F5;
    static final int ACCENT = 0xFFE0A458;

    private Card() { }

    // DESK 用の要約。ConTodo の画面と DESK の画面のどちらからも届く
    static JSONObject desk(Context c) {
        try {
            return new JSONObject(W.p(c).getString("desk", "{}"));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    static boolean isToday(long at) {
        if (at <= 0) return false;
        Calendar a = Calendar.getInstance();
        a.setTimeInMillis(at);
        Calendar n = Calendar.getInstance();
        return a.get(Calendar.YEAR) == n.get(Calendar.YEAR) && a.get(Calendar.DAY_OF_YEAR) == n.get(Calendar.DAY_OF_YEAR);
    }

    static int toMin(String hm) {
        if (hm == null) return 0;
        String[] p = hm.split(":");
        try {
            return Integer.parseInt(p[0].trim()) * 60 + (p.length > 1 ? Integer.parseInt(p[1].trim()) : 0);
        } catch (Exception e) {
            return 0;
        }
    }

    static String hhmm(int min) {
        return String.format(Locale.US, "%d:%02d", (min / 60) % 24, min % 60);
    }

    static int nowMin() {
        Calendar c = Calendar.getInstance();
        return c.get(Calendar.HOUR_OF_DAY) * 60 + c.get(Calendar.MINUTE);
    }

    static String yen(long n) {
        return (n < 0 ? "−¥" : "¥") + String.format(Locale.JAPAN, "%,d", Math.abs(n));
    }

    static void color(SpannableStringBuilder sb, int from, int color) {
        sb.setSpan(new ForegroundColorSpan(color), from, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    static void small(SpannableStringBuilder sb, int from) {
        sb.setSpan(new RelativeSizeSpan(0.85f), from, sb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    // 半透明のカード（DESK 由来の3つ）
    static RemoteViews glass(Context c, String label, String action, int rc) {
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_card);
        v.setImageViewResource(R.id.bg, R.drawable.w_glass);
        v.setTextViewText(R.id.w_label, label);
        v.setTextColor(R.id.w_label, FAINT);
        v.setTextColor(R.id.w_right, FAINT);
        v.setTextColor(R.id.w_big, TEXT);
        v.setTextColor(R.id.w_unit, SUB);
        v.setTextColor(R.id.w_body, TEXT);
        v.setTextColor(R.id.w_foot, SUB);
        v.setViewVisibility(R.id.w_bigrow, View.GONE);
        v.setOnClickPendingIntent(R.id.root, W.open(c, action, rc));
        return v;
    }
}
""")

w(PKG_DIR + "/DayWidget.java", r"""package app.contodo;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.os.Build;
import android.os.Bundle;
import android.text.TextPaint;
import android.text.TextUtils;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

// 今日の時間割：カレンダーの時間割（3日・週）の、今日の列だけを描く。
// 時間の軸は画像として描き、ウィジェットの大きさに合わせて、出す時間帯を自動で決める。
public class DayWidget extends AppWidgetProvider {
    static final String ACT_TICK = "app.contodo.DAY_TICK";
    private static final int PAD = 12;      // layout の余白（dp）
    private static final int HEAD = 28;     // 見出しの高さ（dp）
    private static final int NOW = 0xFFE5484D;

    static final class Item {
        int s, e, col, n;
        String title, sub, color;
    }

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context c, AppWidgetManager m, int id, Bundle o) {
        render(c, m, new int[]{id});
    }

    @Override
    public void onDisabled(Context c) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.cancel(tick(c));
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (ACT_TICK.equals(i.getAction())) {
            AppWidgetManager m = AppWidgetManager.getInstance(c);
            render(c, m, m.getAppWidgetIds(new ComponentName(c, DayWidget.class)));
            return;
        }
        super.onReceive(c, i);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject snap = W.snap(c);
        Calendar now = Calendar.getInstance();
        for (int id : ids) {
            try {
                Bundle o = m.getAppWidgetOptions(id);
                int minW = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0);
                int maxW = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_WIDTH, 0);
                int minH = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 0);
                int maxH = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT, 0);
                if (minW <= 0) minW = 250;
                if (maxW <= 0) maxW = minW;
                if (maxH <= 0) maxH = minH > 0 ? minH : 300;
                if (minH <= 0) minH = maxH;
                // 縦向き＝幅は最小・高さは最大、横向き＝幅は最大・高さは最小
                RemoteViews port = build(c, snap, now, minW, maxH);
                boolean same = minW == maxW && minH == maxH;
                m.updateAppWidget(id, same ? port : new RemoteViews(build(c, snap, now, maxW, minH), port));
            } catch (Exception e) {
                // 1つ描けなくても、ほかのウィジェットは続ける
            }
        }
        schedule(c);
    }

    private static PendingIntent tick(Context c) {
        Intent i = new Intent(c, DayWidget.class);
        i.setAction(ACT_TICK);
        return PendingIntent.getBroadcast(c, 301, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    // 「いま」の線を5分ごとに進める。画面が消えて眠っている端末は起こさない（起きたときに追いつく）
    private static void schedule(Context c) {
        try {
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            long step = 300000L;
            long at = (System.currentTimeMillis() / step + 1) * step + 1000;
            if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) am.set(AlarmManager.RTC, at, tick(c));
            else am.setExact(AlarmManager.RTC, at, tick(c));
        } catch (Exception e) {
            // 予約できなくても30分ごとの更新で追いつく
        }
    }

    // その日の予定・シフト。終日は s = -1
    static List<Item> items(JSONObject day) {
        List<Item> out = new ArrayList<>();
        if (day == null) return out;
        JSONArray t = day.optJSONArray("t");
        if (t != null) {
            for (int k = 0; k < t.length(); k++) {
                JSONArray a = t.optJSONArray(k);
                if (a == null) continue;
                Item it = new Item();
                it.s = a.optInt(0, -1);
                it.e = Math.min(1440, a.optInt(1, -1));
                it.title = a.optString(2, "");
                it.color = a.optString(3, "");
                it.sub = a.optString(4, "");
                out.add(it);
            }
            return out;
        }
        // 古い版の画面が書いた要約（終わりの時刻がない）
        JSONArray l = day.optJSONArray("l");
        for (int k = 0; l != null && k < l.length(); k++) {
            JSONArray a = l.optJSONArray(k);
            if (a == null) continue;
            Item it = new Item();
            String r = a.optString(0, "");
            it.title = a.optString(1, "");
            it.color = a.optString(2, "").length() > 0 ? a.optString(2, "") : a.optString(3, "");
            it.sub = "";
            if (r.indexOf(':') < 0) {
                it.s = it.e = -1;
            } else {
                String[] p = r.split("–");
                it.s = Card.toMin(p[0]);
                it.e = p.length > 1 ? Card.toMin(p[1]) : it.s + 60;
                if (it.e <= it.s) it.e = 1440;
                it.e = Math.min(1440, it.e);
                it.sub = CalendarWidget.shortRange(r);
            }
            out.add(it);
        }
        return out;
    }

    // 重なる予定を横に並べる（画面の ttLayout と同じ）
    private static void arrange(List<Item> list) {
        Collections.sort(list, new Comparator<Item>() {
            @Override
            public int compare(Item a, Item b) {
                return a.s != b.s ? a.s - b.s : b.e - a.e;
            }
        });
        int i = 0;
        while (i < list.size()) {
            int end = list.get(i).e;
            int j = i;
            List<Integer> cols = new ArrayList<>();
            while (j < list.size() && (j == i || list.get(j).s < end)) {
                Item it = list.get(j);
                int k = 0;
                while (k < cols.size() && cols.get(k) > it.s) k++;
                if (k == cols.size()) cols.add(it.e);
                else cols.set(k, it.e);
                it.col = k;
                end = Math.max(end, it.e);
                j++;
            }
            for (int q = i; q < j; q++) list.get(q).n = cols.size();
            i = j;
        }
    }

    // 出す時間帯（時）を決める。入りきるなら予定を全部、入りきらなければ「いま」の1時間前から
    static int[] range(List<Item> timed, int nowMin, float bodyDp) {
        int most = Math.max(3, Math.min(24, (int) (bodyDp / 30f)));   // 1時間は30dpより詰めない
        int least = Math.min(most, Math.max(3, (int) (bodyDp / 44f)));   // 予定が少ない日に、間延びさせない
        int lo = nowMin / 60;
        int hi = Math.min(24, nowMin / 60 + 2);
        for (Item it : timed) {
            lo = Math.min(lo, it.s / 60);
            hi = Math.max(hi, Math.min(24, (it.e + 59) / 60));
        }
        if (hi - lo > most) {
            int a = Math.max(lo, Math.min(nowMin / 60 - 1, hi - most));
            return new int[]{a, a + most};
        }
        if (hi - lo < least && lo > 0 && lo == nowMin / 60) lo--;   // いまの少し前も見えるように
        if (hi - lo < least) hi = Math.min(24, lo + least);
        if (hi - lo < least) lo = Math.max(0, hi - least);
        return new int[]{lo, hi};
    }

    private static int mix(int c, int base, float t) {
        int r = Math.round(((c >> 16) & 255) * t + ((base >> 16) & 255) * (1 - t));
        int g = Math.round(((c >> 8) & 255) * t + ((base >> 8) & 255) * (1 - t));
        int b = Math.round((c & 255) * t + (base & 255) * (1 - t));
        return 0xFF000000 | (r << 16) | (g << 8) | b;
    }

    static RemoteViews build(Context c, JSONObject snap, Calendar now, int wDp, int hDp) {
        JSONObject th = W.theme(snap);
        int bg = W.col(th, "bg", 0xFFF5F6F5);
        int ink = W.col(th, "ink", 0xFF1D2120);
        int ink2 = W.col(th, "ink2", 0xFF6B716E);
        int sun = W.col(th, "sun", 0xFFA5473A);

        String key = W.key(now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, now.get(Calendar.DAY_OF_MONTH));
        int nowMin = now.get(Calendar.HOUR_OF_DAY) * 60 + now.get(Calendar.MINUTE);
        int dow = now.get(Calendar.DAY_OF_WEEK) - 1;
        JSONObject days = snap.optJSONObject("days");
        JSONObject hol = snap.optJSONObject("hol");
        String holiday = hol != null ? hol.optString(key, "") : "";

        List<Item> timed = new ArrayList<>();
        List<Item> allDay = new ArrayList<>();
        for (Item it : items(days != null ? days.optJSONObject(key) : null)) (it.s < 0 ? allDay : timed).add(it);
        arrange(timed);

        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_day);
        v.setInt(R.id.bg, "setColorFilter", bg);
        v.setTextViewText(R.id.day_title, (now.get(Calendar.MONTH) + 1) + "月" + now.get(Calendar.DAY_OF_MONTH) + "日（"
                + "日月火水木金土".charAt(dow) + "）");
        v.setTextColor(R.id.day_title, dow == 0 || holiday.length() > 0 ? sun : ink);
        String right = holiday;
        if (right.isEmpty()) right = days == null ? "アプリを一度開いてください" : (timed.isEmpty() && allDay.isEmpty() ? "予定なし" : "");
        v.setTextViewText(R.id.day_right, right);
        v.setTextColor(R.id.day_right, holiday.length() > 0 ? sun : ink2);
        v.setImageViewBitmap(R.id.day_img, draw(c, th, timed, allDay, nowMin, wDp - PAD * 2, hDp - PAD * 2 - HEAD));

        StringBuilder say = new StringBuilder("今日の時間割");
        for (Item it : allDay) say.append("、終日 ").append(it.title);
        for (Item it : timed) say.append("、").append(Card.hhmm(it.s)).append(" ").append(it.title);
        v.setContentDescription(R.id.day_img, say.toString());
        v.setOnClickPendingIntent(R.id.root, W.open(c, "day", 33));
        return v;
    }

    private static Bitmap draw(Context c, JSONObject th, List<Item> timed, List<Item> allDay, int nowMin, int wDp, int hDp) {
        wDp = Math.max(60, wDp);
        hDp = Math.max(60, hDp);
        float d = c.getResources().getDisplayMetrics().density;
        // 大きなタブレットでも、画像が重くなりすぎないようにする
        d = (float) Math.min(d, Math.sqrt(1600000.0 / (wDp * hDp)));
        int bg = W.col(th, "bg", 0xFFF5F6F5);
        int ink = W.col(th, "ink", 0xFF1D2120);
        int ink2 = W.col(th, "ink2", 0xFF6B716E);
        int ink3 = W.col(th, "ink3", 0xFFA2A7A4);
        int line = W.col(th, "line", 0xFFE2E4E2);
        int accent = W.col(th, "accent", 0xFF2F4B6E);

        Bitmap bmp = Bitmap.createBitmap(Math.round(wDp * d), Math.round(hDp * d), Bitmap.Config.ARGB_8888);
        Canvas cv = new Canvas(bmp);
        cv.scale(d, d);   // ここから先は dp で考える
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        TextPaint tp = new TextPaint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        Typeface medium = Typeface.create("sans-serif-medium", Typeface.NORMAL);
        float left = 34, right = wDp, top = 0;

        // 終日の予定は、軸の上に並べる（多いときは「ほか」）
        if (!allDay.isEmpty()) {
            int show = Math.min(allDay.size(), wDp >= 220 ? 2 : 1);
            float w = (right - left) / show;
            for (int k = 0; k < show; k++) {
                Item it = allDay.get(k);
                int col = W.parse(it.color, accent);
                block(cv, p, new RectF(left + w * k + 1, 0, left + w * (k + 1) - 2, 18), mix(col, bg, .24f), col);
                String t = it.title + (k == show - 1 && allDay.size() > show ? " ほか" + (allDay.size() - show) : "");
                text(cv, tp, t, left + w * k + 8, 13, w - 14, 11, ink, Typeface.DEFAULT);
            }
            text(cv, tp, "終日", 2, 13, left - 4, 10, ink3, Typeface.DEFAULT);
            top = 22;
        }

        // 隠れている次の予定があれば、下に1行あける
        int[] r = range(timed, nowMin, hDp - top - 8);
        Item later = later(timed, r[1] * 60);
        float bottom = hDp - 6;
        if (later != null) {
            bottom = hDp - 18;
            r = range(timed, nowMin, bottom - top - 8);
            later = later(timed, r[1] * 60);
        }
        float y0 = top + 7, hour = (bottom - y0) / (r[1] - r[0]);
        int from = r[0] * 60, to = r[1] * 60;

        p.setStyle(Paint.Style.FILL);
        p.setColor(mix(accent, bg, .07f));
        cv.drawRect(left, y0, right, bottom, p);
        for (int h = r[0]; h <= r[1]; h++) {
            float y = y0 + (h - r[0]) * hour;
            p.setColor(line);
            cv.drawRect(left, y - .5f, right, y + .5f, p);
            tp.setTextAlign(Paint.Align.RIGHT);
            tp.setTypeface(Typeface.DEFAULT);
            tp.setTextSize(10);
            tp.setColor(ink3);
            cv.drawText(h + ":00", left - 5, y + 3.6f, tp);
            tp.setTextAlign(Paint.Align.LEFT);
        }

        float nowY = nowMin >= from && nowMin <= to ? y0 + (nowMin - from) / 60f * hour : -100;
        cv.save();
        cv.clipRect(left, y0, right, bottom);
        for (Item it : timed) {
            if (it.e <= from || it.s >= to) continue;
            float a = y0 + (Math.max(it.s, from) - from) / 60f * hour;
            float b = y0 + (Math.min(it.e, to) - from) / 60f * hour - 1;
            b = Math.max(b, a + 15);
            float w = (right - left) / it.n;
            float x = left + w * it.col + 1;
            int col = W.parse(it.color, accent);
            // 出している時間帯の外まで続く予定は、端を丸めずに切る
            RectF box = new RectF(x, it.s < from ? a - 8 : a, x + w - 2, it.e > to ? b + 9 : b);
            block(cv, p, box, mix(col, bg, .26f), col);
            float tx = box.left + 8, tw = box.width() - 11;
            // 「いま」の線が題名に重なるときは、題名を線の下へずらす
            if (nowY > a - 2 && nowY < a + 30 && b - nowY >= 32) a = nowY + 1;
            if (b - a >= 30) {
                text(cv, tp, it.title, tx, a + 14, tw, 12, ink, medium);
                text(cv, tp, it.sub, tx, a + 27, tw, 10, ink2, Typeface.DEFAULT);
            } else {
                // 低い箱は1行に。題名を先に置き、残りに時刻を入れる
                float base = a + Math.min(b - a, 20) / 2 + 4;
                float used = text(cv, tp, it.title, tx, base, tw, 11, ink, medium);
                if (tw - used > 40) text(cv, tp, it.sub, tx + used + 6, base, tw - used - 6, 10, ink2, Typeface.DEFAULT);
            }
        }
        cv.restore();
        if (nowY >= 0) {
            p.setColor(NOW);
            cv.drawRect(left, nowY - 1, right, nowY + 1, p);
            cv.drawCircle(left, nowY, 4, p);
        }

        if (later != null) {
            int more = 0;
            for (Item it : timed) if (it.s >= to && it != later) more++;
            text(cv, tp, "↓ " + Card.hhmm(later.s) + "  " + later.title + (more > 0 ? "  ほか" + more + "件" : ""),
                    left, hDp - 4, right - left, 11, ink2, Typeface.DEFAULT);
        }
        return bmp;
    }

    private static Item later(List<Item> timed, int to) {
        for (Item it : timed) if (it.s >= to) return it;
        return null;
    }

    private static void block(Canvas cv, Paint p, RectF box, int fill, int edge) {
        Path round = new Path();
        round.addRoundRect(box, 5, 5, Path.Direction.CW);
        cv.save();
        cv.clipPath(round);
        p.setStyle(Paint.Style.FILL);
        p.setColor(fill);
        cv.drawRect(box, p);
        p.setColor(edge);
        cv.drawRect(box.left, box.top, box.left + 3, box.bottom, p);
        cv.restore();
    }

    // 1行の文字。入りきらなければ「…」。使った幅を返す
    private static float text(Canvas cv, TextPaint tp, String s, float x, float y, float w, float size, int color, Typeface f) {
        if (s == null || s.length() == 0 || w < 8) return 0;
        tp.setTextAlign(Paint.Align.LEFT);
        tp.setTypeface(f);
        tp.setTextSize(size);
        tp.setColor(color);
        String t = TextUtils.ellipsize(s.replace('\n', ' '), tp, w, TextUtils.TruncateAt.END).toString();
        cv.drawText(t, x, y, tp);
        return tp.measureText(t);
    }
}
""")

w(PKG_DIR + "/TimelineWidget.java", r"""package app.contodo;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.text.SpannableStringBuilder;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;

public class TimelineWidget extends AppWidgetProvider {
    static final String ACT_TICK = "app.contodo.TL_TICK";

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (ACT_TICK.equals(i.getAction())) {
            Widgets.updateAll(c);
            return;
        }
        super.onReceive(c, i);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject d = Card.desk(c);
        boolean today = Card.isToday(d.optLong("at", 0));
        int now = Card.nowMin();

        // [開始, 終了, 題名]
        List<Object[]> blocks = new ArrayList<>();
        JSONArray arr = today ? d.optJSONArray("blocks") : null;
        if (arr != null) {
            for (int k = 0; k < arr.length(); k++) {
                JSONObject b = arr.optJSONObject(k);
                if (b == null) continue;
                int s = Card.toMin(b.optString("start"));
                int e = Card.toMin(b.optString("end"));
                if (e <= s) e += 1440; // 日をまたぐシフト
                blocks.add(new Object[]{s, e, b.optString("title", "（無題）")});
            }
        }

        Object[] cur = null;
        List<Object[]> next = new ArrayList<>();
        for (Object[] b : blocks) {
            int s = (Integer) b[0], e = (Integer) b[1];
            if (cur == null && s <= now && now < e) cur = b;
            else if (s > now) next.add(b);
        }

        Calendar cal = Calendar.getInstance();
        RemoteViews v = Card.glass(c, "今日の流れ", "desk", 31);
        v.setTextViewText(R.id.w_right, (cal.get(Calendar.MONTH) + 1) + "/" + cal.get(Calendar.DAY_OF_MONTH)
                + "（" + "日月火水木金土".charAt(cal.get(Calendar.DAY_OF_WEEK) - 1) + "）");

        SpannableStringBuilder sb = new SpannableStringBuilder();
        if (d.optLong("at", 0) == 0) {
            sb.append("アプリを一度開くと、ここに今日の予定が出る。");
            Card.color(sb, 0, Card.SUB);
        } else {
            if (cur != null) {
                sb.append("● ");
                Card.color(sb, 0, Card.ACCENT);
                sb.append((String) cur[2]).append("\n");
                int a = sb.length();
                sb.append(Card.hhmm((Integer) cur[0])).append("–").append(Card.hhmm((Integer) cur[1]));
                Card.color(sb, a, Card.SUB);
                Card.small(sb, a);
            } else {
                int a = sb.length();
                sb.append("いまは予定なし");
                Card.color(sb, a, Card.SUB);
            }
            for (int k = 0; k < next.size() && k < 3; k++) {
                sb.append("\n");
                int a = sb.length();
                sb.append(Card.hhmm((Integer) next.get(k)[0])).append("  ");
                Card.color(sb, a, Card.SUB);
                sb.append((String) next.get(k)[2]);
            }
            if (cur == null && next.isEmpty()) {
                sb.append("\n");
                int a = sb.length();
                sb.append("この先の予定もなし");
                Card.color(sb, a, Card.SUB);
            }
        }
        v.setTextViewText(R.id.w_body, sb);

        JSONObject f = d.optJSONObject("focus");
        int min = today && f != null ? f.optInt("min") : 0;
        v.setTextViewText(R.id.w_foot, "集中 " + min + " 分 ・ 残タスク " + d.optInt("remain", 0));
        m.updateAppWidget(ids, v);

        // 次の区切り（予定の始まり・終わり、または日付が変わる時刻）で描き直す
        int nextAt = 1440;
        for (Object[] b : blocks) {
            int s = (Integer) b[0], e = (Integer) b[1];
            if (s > now) nextAt = Math.min(nextAt, s);
            if (e > now) nextAt = Math.min(nextAt, e);
        }
        schedule(c, nextAt);
    }

    private static void schedule(Context c, int atMin) {
        try {
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            Calendar t = Calendar.getInstance();
            t.set(Calendar.HOUR_OF_DAY, 0);
            t.set(Calendar.MINUTE, 0);
            t.set(Calendar.SECOND, 5);
            t.set(Calendar.MILLISECOND, 0);
            t.add(Calendar.MINUTE, atMin);
            Intent i = new Intent(c, TimelineWidget.class);
            i.setAction(ACT_TICK);
            PendingIntent pi = PendingIntent.getBroadcast(c, 300, i,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            // 端末を起こさない。画面がついたときに追いつけば足りる
            am.set(AlarmManager.RTC, t.getTimeInMillis(), pi);
        } catch (Exception e) {
            // 予約できなくても30分ごとの更新で追いつく
        }
    }
}
""")

w(PKG_DIR + "/TasksWidget.java", r"""package app.contodo;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.text.SpannableStringBuilder;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

public class TasksWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject d = Card.desk(c);
        RemoteViews v = Card.glass(c, "やること", "tasks", 32);
        v.setTextViewText(R.id.w_right, String.valueOf(d.optInt("remain", 0)));

        SpannableStringBuilder sb = new SpannableStringBuilder();
        JSONArray arr = d.optJSONArray("tasks");
        if (arr == null || arr.length() == 0) {
            sb.append(d.optLong("at", 0) == 0 ? "アプリを一度開くと、ここに出る。" : "残っているタスクはない。");
            Card.color(sb, 0, Card.SUB);
        } else {
            int n = Math.min(5, arr.length());
            for (int k = 0; k < n; k++) {
                JSONObject t = arr.optJSONObject(k);
                if (t == null) continue;
                if (sb.length() > 0) sb.append("\n");
                int a = sb.length();
                sb.append("○  ");
                Card.color(sb, a, Card.SUB);
                sb.append(t.optString("text"));
                String step = t.optString("step", "");
                if (!step.isEmpty()) {
                    sb.append("\n");
                    int b = sb.length();
                    sb.append("    → ").append(step);
                    Card.color(sb, b, Card.SUB);
                    Card.small(sb, b);
                }
            }
        }
        v.setTextViewText(R.id.w_body, sb);
        v.setTextViewText(R.id.w_foot, "");
        m.updateAppWidget(ids, v);
    }
}
""")

w(PKG_DIR + "/FocusWidget.java", r"""package app.contodo;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

public class FocusWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject d = Card.desk(c);
        boolean today = Card.isToday(d.optLong("at", 0));
        JSONObject f = d.optJSONObject("focus");
        int min = today && f != null ? f.optInt("min") : 0;
        int count = today && f != null ? f.optInt("count") : 0;
        int streak = f != null ? f.optInt("streak") : 0;

        // タイマーが動いているかは、ConTodo 本体の状態を見る
        JSONObject t = W.snap(c).optJSONObject("timer");
        boolean running = t != null && t.optBoolean("running") && t.optLong("endAt", 0) > System.currentTimeMillis();

        RemoteViews v = Card.glass(c, "集中", "timer", 33);
        v.setTextViewText(R.id.w_right, running ? "進行中" : "");
        v.setTextColor(R.id.w_right, Card.ACCENT);
        v.setViewVisibility(R.id.w_bigrow, View.VISIBLE);
        v.setTextViewText(R.id.w_big, String.valueOf(min));
        v.setTextViewText(R.id.w_unit, "分");
        v.setTextViewText(R.id.w_body, "今日 " + count + " 本 ・ 連続 " + streak + " 日");
        v.setTextColor(R.id.w_body, Card.SUB);
        v.setTextViewText(R.id.w_foot, "終業 " + Card.hhmm(Card.toMin(d.optString("dayEnd", "18:00"))));
        m.updateAppWidget(ids, v);
    }
}
""")

w(PKG_DIR + "/MoneyWidget.java", r"""package app.contodo;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.text.SpannableStringBuilder;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.Locale;

// 家計簿：今月の支出、予算の残り、多いカテゴリ。色は ConTodo のテーマに合わせる
public class MoneyWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject snap = W.snap(c);
        JSONObject th = W.theme(snap);
        int bg = W.col(th, "bg", 0xFFF5F6F5);
        int ink = W.col(th, "ink", 0xFF1D2120);
        int ink2 = W.col(th, "ink2", 0xFF6B716E);
        int ink3 = W.col(th, "ink3", 0xFFA2A7A4);
        int accent = W.col(th, "accent", 0xFF2F4B6E);
        int danger = W.col(th, "sun", 0xFFA5473A);

        Calendar cal = Calendar.getInstance();
        String ym = String.format(Locale.US, "%04d-%02d", cal.get(Calendar.YEAR), cal.get(Calendar.MONTH) + 1);
        JSONObject mo = snap.optJSONObject("money");
        // 月が変わった直後は、アプリを開くまで前の月の数字を出さない
        if (mo != null && !ym.equals(mo.optString("ym"))) mo = null;

        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_card);
        v.setImageViewResource(R.id.bg, R.drawable.w_round);
        v.setInt(R.id.bg, "setColorFilter", bg);
        v.setTextViewText(R.id.w_label, (cal.get(Calendar.MONTH) + 1) + "月の支出");
        v.setTextColor(R.id.w_label, ink3);
        v.setViewVisibility(R.id.w_bigrow, View.VISIBLE);
        v.setTextViewText(R.id.w_big, Card.yen(mo != null ? mo.optLong("total") : 0));
        v.setTextColor(R.id.w_big, ink);
        v.setTextViewText(R.id.w_unit, "");
        v.setTextViewText(R.id.w_right, mo != null ? mo.optInt("count") + "件" : "");
        v.setTextColor(R.id.w_right, ink3);

        SpannableStringBuilder sb = new SpannableStringBuilder();
        if (mo != null && mo.optLong("budget") > 0) {
            long left = mo.optLong("left");
            int a = sb.length();
            if (left < 0) {
                sb.append("予算を ").append(Card.yen(-left)).append(" 超えています");
                Card.color(sb, a, danger);
            } else {
                sb.append("残り ").append(Card.yen(left));
                if (mo.optInt("days") > 0) sb.append(" ・ 1日 ").append(Card.yen(mo.optLong("perDay")));
                Card.color(sb, a, ink2);
            }
        }
        JSONArray cats = mo != null ? mo.optJSONArray("cats") : null;
        if (cats != null) {
            for (int k = 0; k < cats.length(); k++) {
                JSONArray it = cats.optJSONArray(k);
                if (it == null) continue;
                if (sb.length() > 0) sb.append("\n");
                int a = sb.length();
                sb.append("● ");
                Card.color(sb, a, W.parse(it.optString(2), ink2));
                sb.append(it.optString(0)).append("  ");
                int b = sb.length();
                sb.append(Card.yen(it.optLong(1)));
                Card.color(sb, b, ink2);
            }
        }
        if (sb.length() == 0) {
            sb.append(mo == null ? "アプリを開くと、今月の支出が出る。" : "今月の記録はまだない。");
            Card.color(sb, 0, ink3);
        }
        v.setTextViewText(R.id.w_body, sb);
        v.setTextColor(R.id.w_body, ink);

        v.setTextViewText(R.id.w_foot, "＋ 支出を入れる");
        v.setTextColor(R.id.w_foot, accent);
        v.setOnClickPendingIntent(R.id.w_foot, W.open(c, "spend", 42));
        v.setOnClickPendingIntent(R.id.root, W.open(c, "money", 41));
        m.updateAppWidget(ids, v);
    }
}
""")

# ---------------------------------------------------------------- デジタルデトックス
# 画面時間は、端末の「使用状況」から端末の中だけで数える（保存も送信もしない）。
# ユーザーが設定で「使用状況へのアクセス」を許可したときだけ働く。
w(PKG_DIR + "/Usage.java", r"""package app.contodo;

import android.app.AppOpsManager;
import android.app.usage.UsageEvents;
import android.app.usage.UsageStatsManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Build;
import android.os.Process;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

final class Usage {
    private Usage() { }

    static boolean hasAccess(Context c) {
        try {
            AppOpsManager a = (AppOpsManager) c.getSystemService(Context.APP_OPS_SERVICE);
            if (a == null) return false;
            int mode = Build.VERSION.SDK_INT >= 29
                    ? a.unsafeCheckOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.getPackageName())
                    : a.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.getPackageName());
            return mode == AppOpsManager.MODE_ALLOWED;
        } catch (Exception e) {
            return false;
        }
    }

    static String dur(long min) {
        if (min < 60) return min + "分";
        long h = min / 60;
        long m = min % 60;
        return m == 0 ? h + "時間" : h + "時間" + m + "分";
    }

    static long dayStart(int daysAgo) {
        Calendar c = Calendar.getInstance();
        c.set(Calendar.HOUR_OF_DAY, 0);
        c.set(Calendar.MINUTE, 0);
        c.set(Calendar.SECOND, 0);
        c.set(Calendar.MILLISECOND, 0);
        c.add(Calendar.DAY_OF_MONTH, -daysAgo);
        return c.getTimeInMillis();
    }

    static final class Result {
        long[] starts;
        long[] perDay;
        int[] pickups;
        boolean pickupsOk;
        Map<String, Long> todayPkg = new HashMap<>();

        long todayMin() {
            return Math.round(perDay[perDay.length - 1] / 60000.0);
        }
    }

    // 画面時間に数えるのは、ランチャーに出る一般のアプリだけ（ホーム画面・システムUI・入力などは除く）
    private static final class Counter {
        final PackageManager pm;
        final String home;
        final Result r;
        final Map<String, Boolean> ok = new HashMap<>();

        Counter(PackageManager pm, Result r) {
            this.pm = pm;
            this.r = r;
            this.home = homePackage(pm);
        }

        boolean counts(String pkg) {
            Boolean b = ok.get(pkg);
            if (b != null) return b;
            boolean v;
            try {
                v = !pkg.equals(home) && !pkg.equals("com.android.systemui") && pm.getLaunchIntentForPackage(pkg) != null;
            } catch (Exception e) {
                v = false;
            }
            ok.put(pkg, v);
            return v;
        }

        void add(String pkg, long s, long e) {
            if (e <= s || !counts(pkg)) return;
            int n = r.starts.length;
            for (int i = 0; i < n; i++) {
                long ds = r.starts[i];
                long de = i + 1 < n ? r.starts[i + 1] : Long.MAX_VALUE;
                long a = Math.max(s, ds);
                long b = Math.min(e, de);
                if (b > a) {
                    r.perDay[i] += b - a;
                    if (i == n - 1) {
                        Long old = r.todayPkg.get(pkg);
                        r.todayPkg.put(pkg, (old == null ? 0L : old) + (b - a));
                    }
                }
            }
        }
    }

    static String homePackage(PackageManager pm) {
        try {
            Intent h = new Intent(Intent.ACTION_MAIN);
            h.addCategory(Intent.CATEGORY_HOME);
            ResolveInfo ri = pm.resolveActivity(h, PackageManager.MATCH_DEFAULT_ONLY);
            if (ri != null && ri.activityInfo != null) return ri.activityInfo.packageName;
        } catch (Exception e) {
            // 見つからなければ、ホーム画面の除外はしない
        }
        return "";
    }

    // 直近 days 日（今日を含む）の画面時間を、アプリの「前面にいた時間」から数える
    static Result compute(Context c, int days) {
        Result r = new Result();
        r.starts = new long[days];
        r.perDay = new long[days];
        r.pickups = new int[days];
        r.pickupsOk = Build.VERSION.SDK_INT >= 28;
        for (int i = 0; i < days; i++) r.starts[i] = dayStart(days - 1 - i);
        UsageStatsManager usm = (UsageStatsManager) c.getSystemService(Context.USAGE_STATS_SERVICE);
        if (usm == null) return r;
        long now = System.currentTimeMillis();
        // 日付をまたいで前面にいたアプリを拾うため、少し前から読む
        UsageEvents ev = usm.queryEvents(r.starts[0] - 3L * 3600000L, now);
        if (ev == null) return r;
        Counter ct = new Counter(c.getPackageManager(), r);
        UsageEvents.Event e = new UsageEvents.Event();
        Map<String, Integer> open = new HashMap<>();
        Map<String, Long> since = new HashMap<>();
        while (ev.hasNextEvent()) {
            ev.getNextEvent(e);
            int t = e.getEventType();
            long ts = e.getTimeStamp();
            String pkg = e.getPackageName();
            if (t == 1 && pkg != null) {            // アプリが前面に来た
                Integer n = open.get(pkg);
                if (n == null || n == 0) {
                    since.put(pkg, ts);
                    open.put(pkg, 1);
                } else {
                    open.put(pkg, n + 1);
                }
            } else if (t == 2 && pkg != null) {     // 前面から外れた
                Integer n = open.get(pkg);
                if (n != null && n > 0) {
                    open.put(pkg, n - 1);
                    if (n == 1) {
                        Long s = since.remove(pkg);
                        if (s != null) ct.add(pkg, s, ts);
                    }
                }
            } else if (t == 16 || t == 17) {        // 画面が消えた・ロックされた
                for (Map.Entry<String, Long> en : since.entrySet()) ct.add(en.getKey(), en.getValue(), ts);
                since.clear();
                open.clear();
            } else if (t == 15) {                   // 画面がついた
                for (int i = days - 1; i >= 0; i--) {
                    if (ts >= r.starts[i]) {
                        r.pickups[i]++;
                        break;
                    }
                }
            }
        }
        // いま使っているアプリは、いままでの分を数える
        for (Map.Entry<String, Long> en : since.entrySet()) ct.add(en.getKey(), en.getValue(), now);
        return r;
    }

    static long todayMinutes(Context c) {
        return compute(c, 1).todayMin();
    }

    // from〜to の間に画面がついた回数。数えられない端末は -1
    static int pickups(Context c, long from, long to) {
        if (Build.VERSION.SDK_INT < 28 || !hasAccess(c)) return -1;
        try {
            UsageStatsManager usm = (UsageStatsManager) c.getSystemService(Context.USAGE_STATS_SERVICE);
            if (usm == null || to <= from) return -1;
            UsageEvents ev = usm.queryEvents(from, to);
            if (ev == null) return -1;
            UsageEvents.Event e = new UsageEvents.Event();
            int n = 0;
            while (ev.hasNextEvent()) {
                ev.getNextEvent(e);
                if (e.getEventType() == 15) n++;
            }
            return n;
        } catch (Exception e) {
            return -1;
        }
    }

    static String label(PackageManager pm, String pkg) {
        try {
            return pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)).toString();
        } catch (Exception e) {
            return pkg;
        }
    }

    // 今日よく使ったアプリ（[名前, 分]）
    static List<Object[]> top(Context c, Result r, int n) {
        List<Map.Entry<String, Long>> list = new ArrayList<>(r.todayPkg.entrySet());
        Collections.sort(list, (a, b) -> Long.compare(b.getValue(), a.getValue()));
        List<Object[]> out = new ArrayList<>();
        PackageManager pm = c.getPackageManager();
        for (Map.Entry<String, Long> en : list) {
            if (out.size() >= n) break;
            long m = Math.round(en.getValue() / 60000.0);
            if (m < 1) break;
            out.add(new Object[]{label(pm, en.getKey()), m});
        }
        return out;
    }

    // ページ（記録タブ）に渡す要約
    static JSONObject summary(Context c) throws JSONException {
        Result r = compute(c, 7);
        int last = r.perDay.length - 1;
        JSONObject today = new JSONObject();
        today.put("min", r.todayMin());
        today.put("pickups", r.pickupsOk ? r.pickups[last] : -1);
        JSONArray top = new JSONArray();
        for (Object[] t : top(c, r, 5)) top.put(new JSONArray().put(t[0]).put(t[1]));
        today.put("top", top);
        JSONArray days = new JSONArray();
        for (int i = 0; i <= last; i++) {
            Calendar d = Calendar.getInstance();
            d.setTimeInMillis(r.starts[i] + 3600000L);
            days.put(new JSONObject()
                    .put("k", W.key(d.get(Calendar.YEAR), d.get(Calendar.MONTH) + 1, d.get(Calendar.DAY_OF_MONTH)))
                    .put("min", Math.round(r.perDay[i] / 60000.0)));
        }
        return new JSONObject().put("ok", true).put("today", today).put("days", days);
    }
}
""")

w(PKG_DIR + "/Nudge.java", r"""package app.contodo;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import org.json.JSONObject;

import java.util.Calendar;

// 画面時間のお知らせ（目標の8割・到達）、寝る前のお知らせ、「置く」の終わりの通知を、アラームで予約する
final class Nudge {
    static final String ACT_CHECK = "app.contodo.DX_CHECK";
    static final String ACT_BED = "app.contodo.DX_BED";
    static final String ACT_END = "app.contodo.DX_END";
    private static final long CHECK_EVERY = 20L * 60000L;

    private Nudge() { }

    static void saveConfig(Context c, String json) {
        W.p(c).edit().putString("dxcfg", json).apply();
    }

    static JSONObject cfg(Context c) {
        try {
            return new JSONObject(W.p(c).getString("dxcfg", "{}"));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    private static PendingIntent pi(Context c, String action, int rc, int min) {
        Intent i = new Intent(c, DetoxReceiver.class);
        i.setAction(action);
        if (min > 0) i.putExtra("min", min);
        return PendingIntent.getBroadcast(c, rc, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void setAt(Context c, long at, PendingIntent pi, boolean exact) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        try {
            if (exact && !(Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms())) {
                am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
            } else {
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
            }
        } catch (SecurityException e) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
        }
    }

    private static void cancel(Context c, PendingIntent pi) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.cancel(pi);
    }

    static void armAll(Context c) {
        arm(c);
        armBed(c);
    }

    // 画面時間の見守り：20分ごとに確かめる（許可がない・目標が0・オフのときは予約しない）
    static void arm(Context c) {
        JSONObject cfg = cfg(c);
        PendingIntent p = pi(c, ACT_CHECK, 200, 0);
        if (cfg.optInt("goal", 0) > 0 && cfg.optBoolean("nudge", true) && Usage.hasAccess(c)) {
            setAt(c, System.currentTimeMillis() + CHECK_EVERY, p, false);
        } else {
            cancel(c, p);
        }
    }

    static void check(Context c, boolean force) {
        JSONObject cfg = cfg(c);
        int goal = cfg.optInt("goal", 0);
        if (!force && (goal <= 0 || !cfg.optBoolean("nudge", true) || !Usage.hasAccess(c))) return;
        Calendar now = Calendar.getInstance();
        if (!force && now.get(Calendar.HOUR_OF_DAY) < 6) return;   // 夜中は知らせない
        long min = Usage.todayMinutes(c);
        int level = goal > 0 && min >= goal ? 2 : (goal > 0 && min >= goal * 0.8 ? 1 : 0);
        if (force && level == 0) level = 1;
        String key = "dx_sent_" + W.key(now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, now.get(Calendar.DAY_OF_MONTH));
        SharedPreferences p = W.p(c);
        int sent = p.getInt(key, 0);
        if (level > sent || force) {
            p.edit().putInt(key, Math.max(level, sent)).apply();
            Notifier.showUsage(c, level, min, goal > 0 ? goal : 60);
        }
    }

    // 寝る前のお知らせ：次にその時刻が来るときに鳴らす
    static void armBed(Context c) {
        JSONObject cfg = cfg(c);
        PendingIntent p = pi(c, ACT_BED, 201, 0);
        if (!cfg.optBoolean("bedOn", false)) {
            cancel(c, p);
            return;
        }
        int h = 23;
        int m = 0;
        try {
            String[] hm = cfg.optString("bed", "23:00").split(":");
            h = Integer.parseInt(hm[0].trim());
            m = Integer.parseInt(hm[1].trim());
        } catch (Exception e) {
            // 読めなければ 23:00
        }
        Calendar t = Calendar.getInstance();
        t.set(Calendar.HOUR_OF_DAY, h);
        t.set(Calendar.MINUTE, m);
        t.set(Calendar.SECOND, 0);
        t.set(Calendar.MILLISECOND, 0);
        if (t.getTimeInMillis() <= System.currentTimeMillis() + 1000) t.add(Calendar.DAY_OF_MONTH, 1);
        setAt(c, t.getTimeInMillis(), p, true);
    }

    static void bedtime(Context c) {
        Notifier.showBedtime(c);
    }

    // 「置く」の終わりの通知
    static void sessionStart(Context c, long endAt, int min) {
        if (endAt > System.currentTimeMillis()) setAt(c, endAt, pi(c, ACT_END, 210, min), true);
    }

    static void sessionCancel(Context c) {
        cancel(c, pi(c, ACT_END, 210, 0));
    }
}
""")

# レシートの文字認識。写真は端末の中で読み、「行（文字と位置）」だけをページに返す。
# 品名・金額・日付への整理はページ側（JavaScript）で行う
w(PKG_DIR + "/Scan.java", r"""package app.contodo;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.graphics.Rect;
import android.media.ExifInterface;
import android.net.Uri;

import java.io.InputStream;

import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.japanese.JapaneseTextRecognizerOptions;

import org.json.JSONArray;
import org.json.JSONObject;

final class Scan {
    interface Done {
        void on(String json);
    }

    private Scan() { }

    static String fail(String msg) {
        try {
            return new JSONObject().put("ok", false).put("error", msg).toString();
        } catch (Exception e) {
            return "{\"ok\":false}";
        }
    }

    static void fromUri(Context c, Uri uri, Done done) {
        try {
            run(InputImage.fromFilePath(c, uri), done);
        } catch (Exception e) {
            done.on(fail("写真を開けませんでした。"));
        }
    }

    static void fromBitmap(Bitmap b, Done done) {
        run(InputImage.fromBitmap(b, 0), done);
    }

    // 写真から選んだレシート用。端末の向き情報で起こしたあと、読めなければ横向き・逆さまも試す
    // （横向きに撮ったレシートは、そのままだと文字認識がほとんど読めない）
    static void fromUriAuto(Context c, Uri uri, Done done) {
        Bitmap bmp;
        try {
            bmp = load(c, uri);
        } catch (Throwable e) {
            done.on(fail("写真を開けませんでした。"));
            return;
        }
        tryRot(bmp, new int[]{0, 90, 270, 180}, 0, null, -1, done);
    }

    // 長辺が約2600pxになるよう縮めて読み込み、EXIF の向きを直す
    private static Bitmap load(Context c, Uri uri) throws Exception {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        InputStream in = c.getContentResolver().openInputStream(uri);
        BitmapFactory.decodeStream(in, null, o);
        if (in != null) in.close();
        int max = Math.max(o.outWidth, o.outHeight), ss = 1;
        while (max / ss > 2600) ss *= 2;
        o = new BitmapFactory.Options();
        o.inSampleSize = ss;
        in = c.getContentResolver().openInputStream(uri);
        Bitmap b = BitmapFactory.decodeStream(in, null, o);
        if (in != null) in.close();
        if (b == null) throw new Exception("decode");
        int deg = 0;
        try {
            in = c.getContentResolver().openInputStream(uri);
            int ori = new ExifInterface(in).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
            if (in != null) in.close();
            if (ori == ExifInterface.ORIENTATION_ROTATE_90) deg = 90;
            else if (ori == ExifInterface.ORIENTATION_ROTATE_180) deg = 180;
            else if (ori == ExifInterface.ORIENTATION_ROTATE_270) deg = 270;
        } catch (Throwable e) {
            deg = 0;
        }
        if (deg != 0) {
            Matrix m = new Matrix();
            m.postRotate(deg);
            b = Bitmap.createBitmap(b, 0, 0, b.getWidth(), b.getHeight(), m, true);
        }
        return b;
    }

    // レシートらしさ：合計・小計・領収・税などの語が多いほど高い。金額らしい行も少し数える
    static int score(Text t) {
        int s = 0;
        for (Text.TextBlock b : t.getTextBlocks()) {
            for (Text.Line l : b.getLines()) {
                String x = l.getText();
                if (x.matches(".*(合計|小計|領収|お預|お釣|税|点数|TEL|電話|登録番号).*")) s += 3;
                else if (x.matches(".*[¥￥]\\s*[0-9,]+.*") || x.matches(".*[0-9,]+円.*")) s += 1;
            }
        }
        return s;
    }

    private static void tryRot(final Bitmap bmp, final int[] rots, final int i, final String bestJson, final int bestScore, final Done done) {
        final int rot = rots[i];
        final InputImage img = InputImage.fromBitmap(bmp, rot);
        final TextRecognizer rec = TextRecognition.getClient(new JapaneseTextRecognizerOptions.Builder().build());
        rec.process(img)
                .addOnSuccessListener(text -> {
                    int sc = score(text);
                    boolean side = rot % 180 != 0;
                    String json = toJson(text, side ? bmp.getHeight() : bmp.getWidth(), side ? bmp.getWidth() : bmp.getHeight());
                    String bj = bestJson;
                    int bs = bestScore;
                    if (sc > bs) {
                        bj = json;
                        bs = sc;
                    }
                    rec.close();
                    if (bs >= 6 || i + 1 >= rots.length) {
                        bmp.recycle();
                        done.on(bj != null ? bj : json);
                    } else {
                        tryRot(bmp, rots, i + 1, bj, bs, done);
                    }
                })
                .addOnFailureListener(e -> {
                    rec.close();
                    if (i + 1 < rots.length) {
                        tryRot(bmp, rots, i + 1, bestJson, bestScore, done);
                    } else {
                        bmp.recycle();
                        done.on(bestJson != null ? bestJson : fail("読み取りに失敗しました。もう一度試してください。"));
                    }
                });
    }

    private static void run(final InputImage img, final Done done) {
        final TextRecognizer rec = TextRecognition.getClient(new JapaneseTextRecognizerOptions.Builder().build());
        rec.process(img)
                .addOnSuccessListener(text -> {
                    try {
                        done.on(toJson(text, img.getWidth(), img.getHeight()));
                    } finally {
                        rec.close();
                    }
                })
                .addOnFailureListener(e -> {
                    try {
                        done.on(fail("読み取りに失敗しました。もう一度試してください。"));
                    } finally {
                        rec.close();
                    }
                });
    }

    static String toJson(Text text, int w, int h) {
        try {
            JSONArray lines = new JSONArray();
            for (Text.TextBlock b : text.getTextBlocks()) {
                for (Text.Line l : b.getLines()) {
                    Rect r = l.getBoundingBox();
                    if (r == null) continue;
                    // 文字の傾き（度）。傾いて撮った写真で、品名と金額の行をそろえるのに使う
                    double ang = 0;
                    android.graphics.Point[] cp = l.getCornerPoints();
                    if (cp != null && cp.length >= 2) ang = Math.toDegrees(Math.atan2(cp[1].y - cp[0].y, cp[1].x - cp[0].x));
                    lines.put(new JSONObject().put("t", l.getText()).put("x", r.left).put("y", r.top)
                            .put("w", r.width()).put("h", r.height()).put("a", Math.round(ang * 10) / 10.0));
                }
            }
            return new JSONObject().put("ok", true).put("w", w).put("h", h).put("lines", lines).toString();
        } catch (Exception e) {
            return fail("読み取り結果を整えられませんでした。");
        }
    }
}
""")

w(PKG_DIR + "/DetoxReceiver.java", r"""package app.contodo;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class DetoxReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (a == null) return;
        if (a.equals(Nudge.ACT_CHECK)) {
            Nudge.check(c, false);
            Nudge.arm(c);
            Widgets.updateAll(c);
        } else if (a.equals(Nudge.ACT_BED)) {
            Nudge.bedtime(c);
            Nudge.armBed(c);
        } else if (a.equals(Reminders.ACT)) {
            Notifier.showEvent(c, i.getIntExtra("n", 0), i.getStringExtra("title"), i.getStringExtra("body"));
        } else if (a.equals(Nudge.ACT_END)) {
            // アプリを開いている間は、アプリ自身が結果を見せる
            if (!MainActivity.foreground) Notifier.showDetoxEnd(c, i.getIntExtra("min", 0));
        }
    }
}
""")

w(PKG_DIR + "/Reminders.java", r"""package app.contodo;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

// 予定・シフトの始まりと終わりの通知を、端末のアラームで予約する。
// どれを知らせるかはページ（ConTodo）が決めて、次の2週間分を渡してくる。通知するかは端末ごとの設定
final class Reminders {
    static final String ACT = "app.contodo.EVENT";
    private static final int RC = 5000;   // 要求コードの始まり（ほかの予約と重ならないように）
    private static final int MAX = 60;

    private Reminders() { }

    static void save(Context c, String json) {
        W.p(c).edit().putString("evcfg", json == null ? "" : json).apply();
    }

    private static PendingIntent pi(Context c, int n, String title, String body) {
        Intent i = new Intent(c, DetoxReceiver.class);
        i.setAction(ACT);
        i.setData(android.net.Uri.parse("contodo-ev://" + n));   // 1件ずつ別の予約にする
        i.putExtra("n", n);
        if (title != null) i.putExtra("title", title);
        if (body != null) i.putExtra("body", body);
        return PendingIntent.getBroadcast(c, RC + n, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    // 前の予約を全部取り消してから、渡された分を予約し直す
    static void armAll(Context c) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        int prev = W.p(c).getInt("evcount", 0);
        for (int n = 0; n < prev; n++) am.cancel(pi(c, n, null, null));
        int count = 0;
        try {
            JSONObject cfg = new JSONObject(W.p(c).getString("evcfg", "{}"));
            JSONArray items = cfg.optJSONArray("items");
            long now = System.currentTimeMillis();
            for (int k = 0; items != null && k < items.length() && count < MAX; k++) {
                JSONObject it = items.getJSONObject(k);
                long at = it.optLong("at", 0);
                if (at <= now) continue;
                PendingIntent p = pi(c, count, it.optString("title", "予定"), it.optString("body", ""));
                boolean exact = !(Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms());
                try {
                    if (exact) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
                    else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
                } catch (SecurityException e) {
                    am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
                }
                count++;
            }
        } catch (Exception ignored) {
        }
        W.p(c).edit().putInt("evcount", count).apply();
    }
}
""")

w(PKG_DIR + "/BootReceiver.java", r"""package app.contodo;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

// 端末の再起動や、アプリの更新で消えるアラームを付け直す
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            Nudge.armAll(c);
            Reminders.armAll(c);
            Widgets.updateAll(c);
        } else if (Widgets.ACT_MIDNIGHT.equals(a) || Intent.ACTION_DATE_CHANGED.equals(a)
                || Intent.ACTION_TIME_CHANGED.equals(a) || Intent.ACTION_TIMEZONE_CHANGED.equals(a)) {
            // 日付や時刻が変わった。ウィジェットを今日に合わせる
            Widgets.updateAll(c);
        }
    }
}
""")

# ---------------------------------------------------------------- 目覚まし
w(PKG_DIR + "/Wake.java", r"""package app.contodo;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.media.AudioManager;
import android.os.Build;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.Locale;

// 目覚まし。どれを何時に鳴らすかはページ（ConTodo）が決めて渡してくる。
// 予約は次の1件だけを持ち、鳴るたびに次を予約し直す。
// 設定は「端末保護」の領域に置く（夜中の自動更新で再起動しても、ロック解除の前に予約し直せるように）
final class Wake {
    static final String FIRE = "app.contodo.WAKE_FIRE";
    static final String SNZ = "app.contodo.WAKE_SNZ";
    static final String TEST = "app.contodo.WAKE_TEST";
    static final String STOP = "app.contodo.WAKE_STOP";
    static final String SNOOZE = "app.contodo.WAKE_SNOOZE";
    static final String CANCEL = "app.contodo.WAKE_CANCEL";
    static final String CH = "wake_v1";
    static final String CH_INFO = "wake_info_v1";
    static final int ID_RING = 20;
    static final int ID_INFO = 21;
    static final int AUTO_MAX = 3;              // 止められないまま自動でくり返す回数
    private static final long LATE = 600000L;   // 電源が切れていて過ぎた分も、10分以内なら鳴らす

    private Wake() { }

    static SharedPreferences p(Context c) {
        return c.createDeviceProtectedStorageContext().getSharedPreferences("wake", Context.MODE_PRIVATE);
    }

    static JSONObject cfg(Context c) {
        try {
            return new JSONObject(p(c).getString("cfg", "{}"));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    static int snoozeMin(Context c) {
        return Math.max(1, Math.min(60, cfg(c).optInt("snooze", 10)));
    }

    // after より後で、この目覚ましが次に鳴る時刻。無ければ 0
    static long next(JSONObject a, long after) {
        JSONArray days = a.optJSONArray("days");
        if (days == null || days.length() == 0) {
            long at = a.optLong("at", 0);
            return at > after ? at : 0;
        }
        String[] hm = a.optString("time", "").split(":");
        if (hm.length != 2) return 0;
        int h;
        int m;
        try {
            h = Integer.parseInt(hm[0]);
            m = Integer.parseInt(hm[1]);
        } catch (NumberFormatException e) {
            return 0;
        }
        for (int k = 0; k < 8; k++) {
            Calendar t = Calendar.getInstance();
            t.setTimeInMillis(after);
            t.add(Calendar.DAY_OF_MONTH, k);
            t.set(Calendar.HOUR_OF_DAY, h);
            t.set(Calendar.MINUTE, m);
            t.set(Calendar.SECOND, 0);
            t.set(Calendar.MILLISECOND, 0);
            if (t.getTimeInMillis() <= after) continue;
            int dow = t.get(Calendar.DAY_OF_WEEK) - 1;
            for (int j = 0; j < days.length(); j++) {
                if (days.optInt(j, -1) == dow) return t.getTimeInMillis();
            }
        }
        return 0;
    }

    private static PendingIntent pi(Context c, String action, int rc) {
        Intent i = new Intent(c, WakeReceiver.class);
        i.setAction(action);
        return PendingIntent.getBroadcast(c, rc, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void set(Context c, long at, PendingIntent fire) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        try {
            // 目覚まし専用の予約。省電力の間も時刻どおりに鳴り、画面の上に時計の印が出る
            am.setAlarmClock(new AlarmManager.AlarmClockInfo(at, W.open(c, "alarm", 65)), fire);
        } catch (SecurityException e) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, fire);
        }
    }

    private static void unset(Context c, PendingIntent fire) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.cancel(fire);
    }

    static void save(Context c, String json) {
        p(c).edit().putString("cfg", json == null ? "{}" : json).commit();
        arm(c, System.currentTimeMillis());
    }

    // after より後の、いちばん近い1件を予約する
    static long arm(Context c, long after) {
        JSONArray list = cfg(c).optJSONArray("list");
        long best = 0;
        String label = "";
        for (int k = 0; list != null && k < list.length(); k++) {
            JSONObject a = list.optJSONObject(k);
            if (a == null) continue;
            long t = next(a, after);
            if (t > 0 && (best == 0 || t < best)) {
                best = t;
                label = a.optString("label", "");
            }
        }
        p(c).edit().putLong("at", best).putString("label", label).commit();
        if (best > 0) set(c, best, pi(c, FIRE, 201));
        else unset(c, pi(c, FIRE, 201));
        return best;
    }

    // 予約した時刻が来た
    static void fired(Context c) {
        SharedPreferences s = p(c);
        long at = s.getLong("at", 0);
        String label = s.getString("label", "");
        arm(c, Math.max(System.currentTimeMillis(), at));
        clearSnooze(c);
        ring(c, label, 0);
    }

    static void snoozeFired(Context c) {
        SharedPreferences s = p(c);
        String label = s.getString("snzLabel", "");
        int n = s.getInt("snzN", 0);
        clearSnooze(c);
        ring(c, label, n);
    }

    static void ring(Context c, String label, int n) {
        Intent s = new Intent(c, WakeService.class);
        s.putExtra("label", label);
        s.putExtra("n", n);
        try {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(s);
            else c.startService(s);
        } catch (Exception e) {
            // 鳴らす処理を始められない端末では、せめて通知で知らせる
            Log.e("ConTodo", "wake service failed", e);
            info(c, "目覚ましの時刻です", label, false);
        }
    }

    static void stop(Context c) {
        clearSnooze(c);
        c.stopService(new Intent(c, WakeService.class));
    }

    // n = 自動でくり返した回数（自分で押したときは 0 に戻す）
    static long snooze(Context c, String label, int n) {
        long at = System.currentTimeMillis() + snoozeMin(c) * 60000L;
        p(c).edit().putLong("snzAt", at).putString("snzLabel", label).putInt("snzN", n).commit();
        set(c, at, pi(c, SNZ, 202));
        c.stopService(new Intent(c, WakeService.class));
        info(c, "スヌーズ中", clock(at) + " にもう一度鳴ります", true);
        return at;
    }

    static void clearSnooze(Context c) {
        unset(c, pi(c, SNZ, 202));
        p(c).edit().remove("snzAt").remove("snzLabel").remove("snzN").commit();
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) nm.cancel(ID_INFO);
    }

    static void missed(Context c, long at, String label) {
        info(c, "鳴らした目覚ましが止められませんでした", clock(at) + (label.isEmpty() ? "" : "　" + label), false);
    }

    static void test(Context c) {
        set(c, System.currentTimeMillis() + 10000L, pi(c, TEST, 203));
    }

    // 再起動やアプリの更新で予約が消えたあと
    static void restore(Context c) {
        SharedPreferences s = p(c);
        long now = System.currentTimeMillis();
        long at = s.getLong("at", 0);
        long snz = s.getLong("snzAt", 0);
        String label = s.getString("label", "");
        arm(c, now);
        if (at > 0 && at <= now) {
            clearSnooze(c);
            if (now - at <= LATE) ring(c, label, 0);
            else info(c, "目覚ましを鳴らせませんでした", clock(at) + " に電源が切れていました", false);
        } else if (snz > now) {
            set(c, snz, pi(c, SNZ, 202));
            info(c, "スヌーズ中", clock(snz) + " にもう一度鳴ります", true);
        } else if (snz > 0) {
            snoozeFired(c);
        }
    }

    static String clock(long t) {
        Calendar k = Calendar.getInstance();
        k.setTimeInMillis(t);
        return String.format(Locale.US, "%d:%02d", k.get(Calendar.HOUR_OF_DAY), k.get(Calendar.MINUTE));
    }

    private static Notification.Builder builder(Context c, String ch, String name, int importance, boolean quiet) {
        if (Build.VERSION.SDK_INT < 26) return new Notification.Builder(c);
        NotificationChannel k = new NotificationChannel(ch, name, importance);
        if (quiet) {
            k.setSound(null, null);   // 音と振動は WakeService が出す
            k.enableVibration(false);
        }
        k.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) nm.createNotificationChannel(k);
        return new Notification.Builder(c, ch);
    }

    private static Notification.Action act(String title, PendingIntent p) {
        return new Notification.Action.Builder(null, title, p).build();
    }

    // 鳴っている間の通知。画面が消えていれば、全画面（WakeActivity）で出る
    static Notification ringing(Context c, String label) {
        Intent i = new Intent(c, WakeActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_NO_USER_ACTION);
        PendingIntent full = PendingIntent.getActivity(c, 204, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = builder(c, CH, "目覚まし", NotificationManager.IMPORTANCE_HIGH, true);
        b.setSmallIcon(R.drawable.ic_notify)
                .setContentTitle(label.isEmpty() ? "目覚まし" : label)
                .setContentText(clock(System.currentTimeMillis()))
                .setCategory(Notification.CATEGORY_ALARM)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setOngoing(true)
                .setContentIntent(full)
                .setFullScreenIntent(full, true)
                .addAction(act("スヌーズ " + snoozeMin(c) + "分", pi(c, SNOOZE, 205)))
                .addAction(act("止める", pi(c, STOP, 206)));
        if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_MAX);
        if (Build.VERSION.SDK_INT >= 31) b.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE);
        return b.build();
    }

    private static void info(Context c, String title, String body, boolean snoozing) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        Notification.Builder b = snoozing
                ? builder(c, CH_INFO, "目覚ましのスヌーズ", NotificationManager.IMPORTANCE_LOW, true)
                : builder(c, "wake_missed_v1", "鳴らなかった・止められなかった目覚まし", NotificationManager.IMPORTANCE_HIGH, false);
        b.setSmallIcon(R.drawable.ic_notify)
                .setContentTitle(title)
                .setContentText(body)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setContentIntent(W.open(c, "alarm", 66));
        if (snoozing) b.setOngoing(true).addAction(act("止める", pi(c, CANCEL, 207)));
        else b.setAutoCancel(true);
        nm.notify(ID_INFO, b.build());
    }

    // 鳴らない原因になる設定を調べる（ページで知らせる）
    static String status(Context c) {
        JSONObject o = new JSONObject();
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
            AudioManager au = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
            boolean notif = nm != null && nm.areNotificationsEnabled();
            if (notif && Build.VERSION.SDK_INT >= 26) {
                NotificationChannel k = nm.getNotificationChannel(CH);
                notif = k == null || k.getImportance() >= NotificationManager.IMPORTANCE_HIGH;
            }
            o.put("notif", notif);
            o.put("full", Build.VERSION.SDK_INT < 34 || (nm != null && nm.canUseFullScreenIntent()));
            o.put("exact", Build.VERSION.SDK_INT < 31 || (am != null && am.canScheduleExactAlarms()));
            o.put("vol", au != null ? au.getStreamVolume(AudioManager.STREAM_ALARM) : 1);
            o.put("at", p(c).getLong("at", 0));
        } catch (Exception e) {
            // 調べられない項目は出さない
        }
        return o.toString();
    }
}
""")

w(PKG_DIR + "/WakeReceiver.java", r"""package app.contodo;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.PowerManager;
import android.util.Log;

public class WakeReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (a == null) return;
        Log.i("ConTodo", "WAKE " + a);
        if (Wake.FIRE.equals(a) || Wake.SNZ.equals(a) || Wake.TEST.equals(a)) {
            // 鳴らし始めるまでに端末が眠り直さないようにする
            PowerManager pm = (PowerManager) c.getSystemService(Context.POWER_SERVICE);
            if (pm != null) pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "contodo:wakefire").acquire(15000L);
        }
        if (Wake.FIRE.equals(a)) Wake.fired(c);
        else if (Wake.SNZ.equals(a)) Wake.snoozeFired(c);
        else if (Wake.TEST.equals(a)) Wake.ring(c, "目覚ましのテスト", Wake.AUTO_MAX);
        else if (Wake.STOP.equals(a)) Wake.stop(c);
        else if (Wake.SNOOZE.equals(a)) Wake.snooze(c, WakeService.label, 0);
        else if (Wake.CANCEL.equals(a)) Wake.clearSnooze(c);
        else if (Intent.ACTION_TIME_CHANGED.equals(a) || Intent.ACTION_TIMEZONE_CHANGED.equals(a)) {
            Wake.arm(c, System.currentTimeMillis());
        } else if (Intent.ACTION_LOCKED_BOOT_COMPLETED.equals(a) || Intent.ACTION_BOOT_COMPLETED.equals(a)
                || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            Wake.restore(c);
        }
    }
}
""")

w(PKG_DIR + "/WakeService.java", r"""package app.contodo;

import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.media.ToneGenerator;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.util.Log;

// 目覚ましを鳴らし続ける。止める・スヌーズを押すか、5分たつと終わる
public class WakeService extends Service {
    static volatile boolean ringing = false;
    static volatile String label = "";
    private static final long RING_MS = 300000L;
    private static final long[] VIB = {0, 700, 500};

    private final Handler h = new Handler(Looper.getMainLooper());
    private MediaPlayer mp;
    private ToneGenerator tone;
    private Vibrator vib;
    private PowerManager.WakeLock lock;
    private float vol;
    private int n;
    private long startedAt;

    @Override
    public IBinder onBind(Intent i) {
        return null;
    }

    @Override
    public int onStartCommand(Intent i, int flags, int id) {
        String l = i != null ? i.getStringExtra("label") : null;
        label = l == null ? "" : l;
        n = i != null ? i.getIntExtra("n", 0) : 0;
        ringing = true;
        startedAt = System.currentTimeMillis();
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(Wake.ID_RING, Wake.ringing(this, label), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        } else {
            startForeground(Wake.ID_RING, Wake.ringing(this, label));
        }
        h.removeCallbacksAndMessages(null);
        if (lock == null) {
            PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
            if (pm != null) {
                lock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "contodo:wakering");
                lock.setReferenceCounted(false);
            }
        }
        if (lock != null) lock.acquire(RING_MS + 10000L);
        if (mp == null && tone == null) sound();
        else fade();
        vibrate();
        h.postDelayed(new Runnable() {
            @Override
            public void run() {
                // 止められないまま5分。何度か自動でくり返し、それでもだめなら通知だけ残す
                if (n < Wake.AUTO_MAX) {
                    Wake.snooze(WakeService.this, label, n + 1);
                } else {
                    Wake.missed(WakeService.this, startedAt, label);
                    stopSelf();
                }
            }
        }, RING_MS);
        Log.i("ConTodo", "WAKE ringing n=" + n + " player=" + (mp != null) + " tone=" + (tone != null));
        return START_REDELIVER_INTENT;
    }

    private boolean inCall() {
        AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
        return am != null && (am.getMode() == AudioManager.MODE_IN_CALL || am.getMode() == AudioManager.MODE_IN_COMMUNICATION);
    }

    @SuppressWarnings("deprecation")
    private void sound() {
        AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
        if (am != null) am.requestAudioFocus(null, AudioManager.STREAM_ALARM, AudioManager.AUDIOFOCUS_GAIN_TRANSIENT);
        int[] types = {RingtoneManager.TYPE_ALARM, RingtoneManager.TYPE_RINGTONE, RingtoneManager.TYPE_NOTIFICATION};
        for (int t : types) {
            MediaPlayer m = new MediaPlayer();
            try {
                Uri u = RingtoneManager.getActualDefaultRingtoneUri(this, t);
                if (u == null) u = RingtoneManager.getDefaultUri(t);
                if (u == null) throw new Exception("no sound");
                m.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
                m.setDataSource(this, u);
                m.setLooping(true);
                m.prepare();
                mp = m;
                fade();
                m.start();
                return;
            } catch (Exception e) {
                m.release();
                mp = null;
            }
        }
        // 音のファイルが1つも読めないとき（ロック解除の前など）は、端末が作る音で鳴らす
        try {
            tone = new ToneGenerator(AudioManager.STREAM_ALARM, inCall() ? 20 : 100);
            h.post(new Runnable() {
                @Override
                public void run() {
                    if (tone == null) return;
                    tone.startTone(ToneGenerator.TONE_CDMA_ALERT_CALL_GUARD, 900);
                    h.postDelayed(this, 1500);
                }
            });
        } catch (RuntimeException e) {
            Log.e("ConTodo", "wake tone failed", e);
        }
    }

    // 小さい音から20秒かけて大きくする。通話中は小さいまま
    private void fade() {
        if (mp == null) return;
        final boolean call = inCall();
        vol = 0.1f;
        mp.setVolume(vol, vol);
        if (call) return;
        h.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (mp == null) return;
                vol = Math.min(1f, vol + 0.045f);
                mp.setVolume(vol, vol);
                if (vol < 1f) h.postDelayed(this, 1000);
            }
        }, 1000);
    }

    @SuppressWarnings("deprecation")
    private void vibrate() {
        vib = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
        if (vib == null || !vib.hasVibrator()) return;
        AudioAttributes aa = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build();
        if (Build.VERSION.SDK_INT >= 26) vib.vibrate(VibrationEffect.createWaveform(VIB, 0), aa);
        else vib.vibrate(VIB, 0, aa);
    }

    @SuppressWarnings("deprecation")
    @Override
    public void onDestroy() {
        ringing = false;
        h.removeCallbacksAndMessages(null);
        if (mp != null) {
            mp.release();
            mp = null;
        }
        if (tone != null) {
            tone.release();
            tone = null;
        }
        if (vib != null) vib.cancel();
        AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
        if (am != null) am.abandonAudioFocus(null);
        if (lock != null && lock.isHeld()) lock.release();
        Log.i("ConTodo", "WAKE stopped");
        super.onDestroy();
    }
}
""")

w(PKG_DIR + "/WakeActivity.java", r"""package app.contodo;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Calendar;

// 鳴っている間の画面。ロック画面の上に出る。
// 寝起きの目に合わせて、黒地に暗い色だけを使い、画面の明るさも下げる。
// 止めたあとは、明るいロック画面を見せないよう、画面が消えるまで真っ黒のまま上に残る
public class WakeActivity extends Activity {
    private static final int FG = 0xFFA89880;
    private static final int SUB = 0xFF6E6558;
    private static final float DIM = 0.1f;

    private final Handler h = new Handler(Looper.getMainLooper());
    private TextView clock;
    private TextView date;
    private TextView name;
    private LinearLayout root;
    private boolean dark;
    private final BroadcastReceiver off = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            // 画面が消えたら役目は終わり。次に点けたときは、ふつうのロック画面に戻す
            if (dark && !WakeService.ringing) finish();
        }
    };

    private int dp(float v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private TextView text(float dpSize, int color) {
        TextView t = new TextView(this);
        // 文字の大きさの設定に左右されると、時刻が1行に入らないため dp で決める
        t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_DIP, dpSize);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        return t;
    }

    private TextView button(String s, boolean filled) {
        TextView t = text(18, FG);
        t.setText(s);
        t.setClickable(true);
        t.setFocusable(true);
        GradientDrawable g = new GradientDrawable();
        g.setCornerRadius(dp(36));
        if (filled) g.setColor(0xFF2A251E);
        else g.setStroke(dp(1), 0xFF3A352D);
        t.setBackground(g);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(dp(300), dp(72));
        p.topMargin = dp(14);
        t.setLayoutParams(p);
        return t;
    }

    @SuppressWarnings("deprecation")
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (Build.VERSION.SDK_INT >= 27) {
            setShowWhenLocked(true);
            setTurnScreenOn(true);
        } else {
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED
                    | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        }
        getWindow().setStatusBarColor(Color.BLACK);
        getWindow().setNavigationBarColor(Color.BLACK);

        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setBackgroundColor(Color.BLACK);
        root.setPadding(dp(24), dp(24), dp(24), dp(24));
        date = text(16, SUB);
        clock = text(96, FG);
        clock.setTypeface(Typeface.create("sans-serif-thin", Typeface.NORMAL));
        clock.setIncludeFontPadding(false);
        name = text(20, FG);
        name.setMaxLines(2);
        name.setPadding(0, dp(10), 0, dp(34));
        TextView snooze = button("スヌーズ " + Wake.snoozeMin(this) + "分", false);
        TextView stop = button("止める", true);
        root.addView(date);
        root.addView(clock);
        root.addView(name);
        root.addView(snooze);
        root.addView(stop);
        setContentView(root);
        look(false);
        registerReceiver(off, new IntentFilter(Intent.ACTION_SCREEN_OFF));

        snooze.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (WakeService.ringing) {
                    long at = Wake.snooze(WakeActivity.this, WakeService.label, 0);
                    // ロック中は次の時刻を通知で見られるので、黒い画面に明るい吹き出しを出さない
                    WakeService.ringing = false;   // サービスが終わるのを待たずに黒くする
                    if (!locked()) Toast.makeText(getApplicationContext(), Wake.clock(at) + " にもう一度鳴ります", Toast.LENGTH_SHORT).show();
                }
                close();
            }
        });
        stop.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Wake.stop(WakeActivity.this);
                WakeService.ringing = false;
                close();
            }
        });
    }

    private boolean locked() {
        KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
        return km != null && km.isKeyguardLocked();
    }

    // black = 止めたあとの真っ黒な画面。画面を点けたままにする指定を外し、端末の設定の時間で消す
    @SuppressWarnings("deprecation")
    private void look(boolean black) {
        dark = black;
        WindowManager.LayoutParams p = getWindow().getAttributes();
        p.screenBrightness = black ? 0f : DIM;
        getWindow().setAttributes(p);
        if (black) getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().getDecorView().setSystemUiVisibility(black
                ? View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                : 0);
        for (int i = 0; i < root.getChildCount(); i++) {
            root.getChildAt(i).setVisibility(black ? View.INVISIBLE : View.VISIBLE);
        }
        // 黒い画面は、触れば閉じる（ロック画面に進む）。止めるの二度押しでは閉じない
        final long from = SystemClock.elapsedRealtime();
        root.setOnClickListener(black ? new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (SystemClock.elapsedRealtime() - from > 1500L) finish();
            }
        } : null);
        root.setClickable(black);
    }

    // 鳴り終わったとき。ロック中は黒い画面を残し、使っている途中なら元の画面に戻る
    private void close() {
        if (dark) return;
        if (!locked()) {
            finish();
            return;
        }
        look(true);
        Log.i("ConTodo", "WAKE dark");
    }

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            // 通知から止めたときや、時間切れのときも、この画面を閉じる
            if (!WakeService.ringing) {
                close();
                // 黒い画面の間も見張り、スヌーズで鳴り直したら元の画面に戻す
                if (dark && !isFinishing()) h.postDelayed(this, 500);
                return;
            }
            if (dark) look(false);
            Calendar k = Calendar.getInstance();
            String now = Wake.clock(k.getTimeInMillis());
            if (!now.contentEquals(clock.getText())) {
                clock.setText(now);
                date.setText((k.get(Calendar.MONTH) + 1) + "月" + k.get(Calendar.DAY_OF_MONTH) + "日（"
                        + "日月火水木金土".charAt(k.get(Calendar.DAY_OF_WEEK) - 1) + "）");
            }
            if (!WakeService.label.contentEquals(name.getText())) name.setText(WakeService.label);
            h.postDelayed(this, 500);
        }
    };

    @Override
    protected void onStart() {
        super.onStart();
        h.removeCallbacks(tick);
        // 画面が消えている間に鳴り終わっていたら、黒い画面は要らない
        if (!WakeService.ringing) {
            finish();
            return;
        }
        h.post(tick);
    }

    @Override
    protected void onStop() {
        h.removeCallbacks(tick);
        super.onStop();
    }

    @Override
    protected void onDestroy() {
        unregisterReceiver(off);
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        // 寝ぼけて戻るを押しても、鳴ったまま画面だけ消えないようにする
        if (dark) finish();
    }
}
""")

w(PKG_DIR + "/DetoxWidget.java", r"""package app.contodo;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.text.SpannableStringBuilder;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

import java.util.Calendar;
import java.util.List;

// 画面時間：今日の画面時間、目標との比較、よく使ったアプリ、置けた時間。色は ConTodo のテーマに合わせる
public class DetoxWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        render(c, m, ids);
    }

    // 動作確認用：いまの集計を1行で返す
    static String describe(Context c) {
        Usage.Result r = Usage.compute(c, 1);
        return "min=" + r.todayMin() + " pickups=" + (r.pickupsOk ? r.pickups[0] : -1);
    }

    static void render(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        JSONObject snap = W.snap(c);
        JSONObject th = W.theme(snap);
        int bg = W.col(th, "bg", 0xFFF5F6F5);
        int ink = W.col(th, "ink", 0xFF1D2120);
        int ink2 = W.col(th, "ink2", 0xFF6B716E);
        int ink3 = W.col(th, "ink3", 0xFFA2A7A4);
        int accent = W.col(th, "accent", 0xFF2F4B6E);
        int danger = W.col(th, "sun", 0xFFA5473A);

        JSONObject dx = snap.optJSONObject("detox");
        Calendar cal = Calendar.getInstance();
        String todayKey = W.key(cal.get(Calendar.YEAR), cal.get(Calendar.MONTH) + 1, cal.get(Calendar.DAY_OF_MONTH));
        boolean fresh = dx != null && todayKey.equals(snap.optString("todayKey"));
        int placed = fresh ? dx.optInt("placed") : 0;
        int streak = dx != null ? dx.optInt("streak") : 0;
        int goal = Nudge.cfg(c).optInt("goal", dx != null ? dx.optInt("goal", 0) : 0);

        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_card);
        v.setImageViewResource(R.id.bg, R.drawable.w_round);
        v.setInt(R.id.bg, "setColorFilter", bg);
        v.setTextViewText(R.id.w_label, "画面時間");
        v.setTextColor(R.id.w_label, ink3);
        v.setTextViewText(R.id.w_right, streak > 0 ? "置けた連続 " + streak + "日" : "");
        v.setTextColor(R.id.w_right, ink3);
        v.setOnClickPendingIntent(R.id.root, W.open(c, "usage", 51));
        v.setOnClickPendingIntent(R.id.w_foot, W.open(c, "detox", 52));

        SpannableStringBuilder sb = new SpannableStringBuilder();
        if (!Usage.hasAccess(c)) {
            v.setViewVisibility(R.id.w_bigrow, View.GONE);
            sb.append("タップして「使用状況へのアクセス」を許可すると、今日の画面時間が出ます。");
            Card.color(sb, 0, ink2);
            v.setTextViewText(R.id.w_foot, "置けた " + placed + "分 ・ ＋ 置く");
        } else {
            Usage.Result r = Usage.compute(c, 1);
            long min = r.todayMin();
            boolean over = goal > 0 && min > goal;
            v.setViewVisibility(R.id.w_bigrow, View.VISIBLE);
            v.setTextViewText(R.id.w_big, Usage.dur(min));
            v.setTextColor(R.id.w_big, over ? danger : ink);
            v.setTextViewText(R.id.w_unit, goal > 0 ? "/ 目標 " + Usage.dur(goal) : "");
            v.setTextColor(R.id.w_unit, ink3);
            if (goal > 0) {
                int cells = 10;
                int filled = (int) Math.min(cells, Math.round(cells * min / (double) goal));
                StringBuilder bar = new StringBuilder();
                for (int k = 0; k < cells; k++) bar.append(k < filled ? "▰" : "▱");
                int a = sb.length();
                sb.append(bar).append("  ").append(String.valueOf(Math.min(999, Math.round(100.0 * min / goal)))).append("%");
                Card.color(sb, a, over ? danger : accent);
            }
            List<Object[]> top = Usage.top(c, r, 3);
            for (Object[] t : top) {
                if (sb.length() > 0) sb.append("\n");
                int a = sb.length();
                sb.append("● ");
                Card.color(sb, a, ink3);
                int b = sb.length();
                sb.append((String) t[0]).append("  ").append(Usage.dur((Long) t[1]));
                Card.color(sb, b, ink);
            }
            if (sb.length() == 0) {
                sb.append("今日はまだ、ほとんど使っていません。");
                Card.color(sb, 0, ink2);
            }
            v.setTextViewText(R.id.w_foot, (r.pickupsOk ? "点けた " + r.pickups[0] + "回 ・ " : "") + "置けた " + placed + "分 ・ ＋ 置く");
        }
        v.setTextViewText(R.id.w_body, sb);
        v.setTextColor(R.id.w_body, ink);
        v.setTextColor(R.id.w_foot, accent);
        m.updateAppWidget(ids, v);
    }
}
""")

# 動作確認用：エミュレータで「intent extra: selftest」を付けて起動すると、画面時間の集計・予約・通知を一通り動かしてログに出す
w(PKG_DIR + "/Selftest.java", r"""package app.contodo;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

final class Selftest {
    private Selftest() { }

    // カレンダーのウィジェットを画像にして保存する。a = 今月、b = 来月。
    // 同じ View に b を重ねがけして、前に描いた色が残らないことも確かめる（以前はここで青いマスが残った）
    private static void shots(final Context c) throws Exception {
        Calendar now = Calendar.getInstance();
        JSONObject days = new JSONObject();
        int[] shiftDays = {1, 3, 7, 8, 11, 14, 15, 18, 21, 22, 25, 28};
        for (int off = 0; off <= 1; off++) {
            for (int d : shiftDays) {
                Calendar k = Calendar.getInstance();
                k.set(Calendar.DAY_OF_MONTH, 1);
                k.add(Calendar.MONTH, off);
                k.set(Calendar.DAY_OF_MONTH, d);
                String range = (d % 7 == 0) ? "10:00–17:00" : "10:00–16:00";
                days.put(W.key(k.get(Calendar.YEAR), k.get(Calendar.MONTH) + 1, k.get(Calendar.DAY_OF_MONTH)),
                        new JSONObject().put("s", new JSONArray().put("#4A6A90")).put("e", 0)
                                .put("l", new JSONArray().put(new JSONArray().put(range).put("カフェ").put("#4A6A90"))));
            }
        }
        String today = W.key(now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, now.get(Calendar.DAY_OF_MONTH));
        days.put(today, new JSONObject().put("s", new JSONArray().put("#4A6A90")).put("e", 1)
                .put("l", new JSONArray().put(new JSONArray().put("10:00–16:00").put("カフェ").put("#4A6A90"))
                        .put(new JSONArray().put("19:00").put("歯医者").put(""))));
        // 祝日（赤字と「祝日」行の確認用）。今日と、今月の5日・12日を祝日にしてみる
        JSONObject hol = new JSONObject().put(today, "テスト祝日")
                .put(W.key(now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, 5), "祝日A")
                .put(W.key(now.get(Calendar.YEAR), now.get(Calendar.MONTH) + 1, 12), "祝日B");
        JSONObject snap = new JSONObject().put("todayKey", today).put("days", days).put("hol", hol);
        W.p(c).edit().putString("snap", snap.toString()).putInt("calOff", 0).putString("calDay", today).commit();
        final RemoteViews a = CalendarWidget.build(c);
        W.p(c).edit().putInt("calOff", 1).commit();
        final RemoteViews b = CalendarWidget.build(c);
        // 日付が変わったとき、月送りが今月に戻ること
        W.p(c).edit().putInt("calOff", 1).putString("calDay", "2000-01-01").commit();
        CalendarWidget.build(c);
        Log.i("ConTodo", "SELFTEST calreset off=" + W.p(c).getInt("calOff", -1) + " day=" + W.p(c).getString("calDay", ""));
        W.p(c).edit().putInt("calOff", 0).commit();

        final CountDownLatch done = new CountDownLatch(1);
        final Exception[] err = new Exception[1];
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override
            public void run() {
                try {
                    float dens = c.getResources().getDisplayMetrics().density;
                    int w = (int) (300 * dens);
                    int h = (int) (300 * dens);
                    File dir = c.getExternalFilesDir(null);
                    View v = a.apply(c, new FrameLayout(c));
                    save(v, w, h, new File(dir, "cal-a.png"));
                    b.reapply(c, v);
                    save(v, w, h, new File(dir, "cal-b.png"));
                } catch (Exception e) {
                    err[0] = e;
                } finally {
                    done.countDown();
                }
            }
        });
        if (!done.await(15, TimeUnit.SECONDS)) throw new Exception("shots timeout");
        if (err[0] == null) dayShots(c);
        if (err[0] != null) throw err[0];
    }

    private static JSONArray tt(int s, int e, String title, String color, String sub) {
        return new JSONArray().put(s).put(e).put(title).put(color).put(sub);
    }

    // 今日の時間割を、いろいろな日・時刻・大きさで描き、1枚に並べて保存する
    private static void dayShots(final Context c) throws Exception {
        JSONArray one = new JSONArray().put(tt(600, 1020, "NC", "#4A6A90", "10–17"));
        JSONArray busy = new JSONArray().put(tt(-1, -1, "ゴミの日", "#5E8F76", "")).put(tt(-1, -1, "家賃", "", ""))
                .put(tt(540, 570, "朝の打ち合わせ", "#C2554D", "9–9:30")).put(tt(600, 1020, "NC", "#4A6A90", "10–17"))
                .put(tt(660, 750, "歯医者の予約がとても長い名前", "#C98A3E", "11–12:30")).put(tt(1110, 1140, "買い物", "", "18:30–19"))
                .put(tt(1200, 1320, "映画", "#8A6495", "20–22"));
        JSONArray wide = new JSONArray().put(tt(420, 480, "ランニング", "#5E8F76", "7–8")).put(tt(600, 960, "カフェ", "#B07D48", "早番 10–16"))
                .put(tt(1260, 1440, "夜勤", "#4A6A90", "21–2"));
        JSONArray old = new JSONArray().put(new JSONArray().put("10:00–17:00").put("NC").put("#4A6A90"))
                .put(new JSONArray().put("19:00").put("歯医者").put("").put("#C2554D"));
        JSONObject dark = new JSONObject().put("bg", "#111314").put("ink", "#E6E8E6").put("ink2", "#9AA09D").put("ink3", "#676D6A")
                .put("line", "#262A2B").put("accent", "#A9B9D6").put("sun", "#D98A7E");
        Object[][] cases = {
                {one, "t", 16, 41, 320, 320, null}, {busy, "t", 11, 20, 320, 400, dark}, {wide, "t", 12, 5, 320, 240, null},
                {null, "t", 23, 50, 320, 320, null}, {old, "l", 8, 10, 180, 320, null}, {busy, "t", 13, 0, 560, 300, null}};
        final List<RemoteViews> rv = new ArrayList<>();
        final List<int[]> size = new ArrayList<>();
        for (Object[] k : cases) {
            Calendar now = Calendar.getInstance();
            now.set(2026, 11, 20, (Integer) k[2], (Integer) k[3]);
            JSONObject snap = new JSONObject().put("days", k[0] == null ? new JSONObject()
                    : new JSONObject().put("2026-12-20", new JSONObject().put((String) k[1], k[0])));
            if (k[6] != null) snap.put("theme", k[6]).put("hol", new JSONObject().put("2026-12-20", "テスト祝日"));
            rv.add(DayWidget.build(c, snap, now, (Integer) k[4], (Integer) k[5]));
            size.add(new int[]{(Integer) k[4], (Integer) k[5]});
        }
        final CountDownLatch done = new CountDownLatch(1);
        final Exception[] err = new Exception[1];
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override
            public void run() {
                try {
                    float dens = c.getResources().getDisplayMetrics().density;
                    for (int k = 0; k < rv.size(); k++) {
                        save(rv.get(k).apply(c, new FrameLayout(c)), (int) (size.get(k)[0] * dens), (int) (size.get(k)[1] * dens),
                                new File(c.getExternalFilesDir(null), "day-" + k + ".png"));
                    }
                } catch (Exception e) {
                    err[0] = e;
                } finally {
                    done.countDown();
                }
            }
        });
        if (!done.await(15, TimeUnit.SECONDS)) throw new Exception("day shots timeout");
        if (err[0] != null) throw err[0];
        Log.i("ConTodo", "SELFTEST day shots saved");
    }

    // レシートの絵（品名は左、金額は右）を描いて、日本語の文字認識にかける。返ってきた「行」をログに出す
    private static void ocr(Context c) throws Exception {
        String[][] rows = {
                {"まいばすけっと 西新宿店", ""}, {"TEL 03-1234-5678", ""}, {"2026年10月11日(日) 18:42", ""}, {"領収書", ""},
                {"牛乳 1000ml", "¥235"}, {"食パン 6枚", "¥178"}, {"バナナ", "¥162"}, {"値引", "-30"},
                {"小計", "¥545"}, {"(内消費税 8%)", "¥40"}, {"合計", "¥545"}, {"お預り", "¥1,000"}, {"お釣り", "¥455"}};
        Bitmap bmp = Bitmap.createBitmap(800, 60 + rows.length * 56 + 40, Bitmap.Config.ARGB_8888);
        Canvas cv = new Canvas(bmp);
        cv.drawColor(Color.WHITE);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(Color.BLACK);
        p.setTextSize(36);
        for (int i = 0; i < rows.length; i++) {
            float y = 70 + i * 56;
            p.setTextAlign(Paint.Align.LEFT);
            cv.drawText(rows[i][0], 40, y, p);
            if (!rows[i][1].isEmpty()) {
                p.setTextAlign(Paint.Align.RIGHT);
                cv.drawText(rows[i][1], 760, y, p);
            }
        }
        final CountDownLatch latch = new CountDownLatch(1);
        final String[] result = new String[1];
        Scan.fromBitmap(bmp, new Scan.Done() {
            @Override
            public void on(String json) {
                result[0] = json;
                latch.countDown();
            }
        });
        if (!latch.await(90, TimeUnit.SECONDS)) throw new Exception("ocr timeout");
        String json = result[0];
        for (int i = 0; i < json.length(); i += 3000) {
            Log.i("ConTodo", "SELFTEST ocr[" + (i / 3000) + "]=" + json.substring(i, Math.min(json.length(), i + 3000)));
        }
        // 写真から選ぶ経路（向きの自動判定つき）：そのままの絵と、90度回した絵をファイルにして読み取る
        for (int deg = 0; deg <= 90; deg += 90) {
            android.graphics.Matrix m = new android.graphics.Matrix();
            m.postRotate(deg);
            Bitmap rb = Bitmap.createBitmap(bmp, 0, 0, bmp.getWidth(), bmp.getHeight(), m, true);
            File f = new File(c.getCacheDir(), "rot" + deg + ".png");
            FileOutputStream fo = new FileOutputStream(f);
            rb.compress(Bitmap.CompressFormat.PNG, 100, fo);
            fo.close();
            final CountDownLatch l2 = new CountDownLatch(1);
            final String[] r2 = new String[1];
            Scan.fromUriAuto(c, android.net.Uri.fromFile(f), new Scan.Done() {
                @Override
                public void on(String j) {
                    r2[0] = j;
                    l2.countDown();
                }
            });
            if (!l2.await(120, TimeUnit.SECONDS)) throw new Exception("auto timeout");
            JSONObject o = new JSONObject(r2[0]);
            int lines = o.optJSONArray("lines") != null ? o.optJSONArray("lines").length() : -1;
            Log.i("ConTodo", "SELFTEST auto deg=" + deg + " ok=" + o.optBoolean("ok") + " lines=" + lines
                    + " hasGoukei=" + r2[0].contains("合計"));
        }
    }

    private static void save(View v, int w, int h, File f) throws Exception {
        v.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY));
        v.layout(0, 0, w, h);
        Bitmap bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        Canvas cv = new Canvas(bmp);
        cv.drawColor(0xFF2B3340);
        v.draw(cv);
        FileOutputStream os = new FileOutputStream(f);
        bmp.compress(Bitmap.CompressFormat.PNG, 100, os);
        os.close();
    }

    // 目覚ましの試験。wake = 25秒後に1回、wakeboot = 6分後に1回（再起動しても予約が残るかを見る）
    static void wake(Context c, String what) {
        try {
            JSONObject thu = new JSONObject().put("time", "07:00").put("days", new JSONArray().put(4));
            Calendar k = Calendar.getInstance();
            k.clear();
            k.set(2026, Calendar.DECEMBER, 24, 7, 0, 0);   // 木曜 7:00 ちょうど → 次は翌週
            long a = k.getTimeInMillis();
            Log.i("ConTodo", "SELFTEST wake next same=" + (Wake.next(thu, a) - a) / 3600000L
                    + "h before=" + (Wake.next(thu, a - 60000L) - a) + " none=" + Wake.next(new JSONObject().put("at", a), a));
            long at = System.currentTimeMillis() + ("wakeboot".equals(what) ? 360000L : 25000L);
            Wake.save(c, new JSONObject().put("v", 1).put("snooze", 1).put("list", new JSONArray().put(
                    new JSONObject().put("id", "t").put("time", "07:00").put("days", new JSONArray())
                            .put("at", at).put("label", "早番の日"))).toString());
            Log.i("ConTodo", "SELFTEST wake status=" + Wake.status(c));
        } catch (Throwable e) {
            Log.e("ConTodo", "SELFTEST wake failed", e);
        }
    }

    static void run(Context c) {
        final String t = "ConTodo";
        try {
            shots(c);
            Log.i(t, "SELFTEST shots saved");
        } catch (Throwable e) {
            Log.e(t, "SELFTEST shots failed", e);
        }
        try {
            ocr(c);
            Log.i(t, "SELFTEST ocr done");
        } catch (Throwable e) {
            Log.e(t, "SELFTEST ocr failed", e);
        }
        try {
            Log.i(t, "SELFTEST start access=" + Usage.hasAccess(c));
            Log.i(t, "SELFTEST summary=" + Usage.summary(c));
            long now = System.currentTimeMillis();
            Log.i(t, "SELFTEST pickups=" + Usage.pickups(c, now - 3600000L, now));
            Nudge.saveConfig(c, "{\"goal\":1,\"nudge\":true,\"bedOn\":true,\"bed\":\"23:59\"}");
            Nudge.armAll(c);
            Nudge.check(c, true);
            Notifier.showBedtime(c);
            Notifier.showDetoxEnd(c, 30);
            Nudge.sessionStart(c, now + 600000L, 10);
            Log.i(t, "SELFTEST widget " + DetoxWidget.describe(c));
            Widgets.updateAll(c);
            Log.i(t, "SELFTEST done");
        } catch (Throwable e) {
            Log.e(t, "SELFTEST failed", e);
        }
    }
}
""")

# ---------------------------------------------------------------- res
w(RES + "/values/strings.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">ConTodo</string>
    <string name="widget_calendar_desc">月のカレンダーと、今日の予定・シフト</string>
    <string name="widget_pomodoro_desc">ポモドーロのタイマーと、今日の進み具合</string>
    <string name="widget_day_desc">今日の予定とシフトを、時間の軸に並べて表示</string>
    <string name="widget_timeline_desc">いまの予定と次の予定（半透明）</string>
    <string name="widget_tasks_desc">残っているタスクと次の一歩（半透明）</string>
    <string name="widget_focus_desc">今日の集中時間と連続日数（半透明）</string>
    <string name="widget_money_desc">今月の支出と予算の残り</string>
    <string name="widget_detox_desc">今日の画面時間と、置けた時間</string>
</resources>
""")

w(RES + "/values/colors.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="app_bg">#F5F6F5</color>
</resources>
""")

# WebView は「アプリのテーマが明るいか暗いか」で端末のダークモードを判断する。
# 明るいテーマ（既定）と、夜用（values-night）の2つを用意して、端末の設定に合わせる。
w(RES + "/values/styles.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="android:Theme.DeviceDefault.Light.NoActionBar">
        <item name="android:windowBackground">@color/app_bg</item>
        <item name="android:statusBarColor">@color/app_bg</item>
        <item name="android:navigationBarColor">@color/app_bg</item>
        <item name="android:windowLightStatusBar">true</item>
    </style>
    <!-- 目覚まし。端末が明るいテーマでも、開く瞬間から黒にする -->
    <style name="WakeTheme" parent="android:Theme.DeviceDefault.NoActionBar">
        <item name="android:windowBackground">@android:color/black</item>
        <item name="android:colorBackground">@android:color/black</item>
        <item name="android:statusBarColor">@android:color/black</item>
        <item name="android:navigationBarColor">@android:color/black</item>
        <item name="android:windowAnimationStyle">@null</item>
        <item name="android:windowDisablePreview">true</item>
    </style>
</resources>
""")

w(RES + "/values-night/styles.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="android:Theme.DeviceDefault.NoActionBar">
        <item name="android:windowBackground">@color/app_bg</item>
        <item name="android:statusBarColor">@color/app_bg</item>
        <item name="android:navigationBarColor">@color/app_bg</item>
        <item name="android:windowLightStatusBar">false</item>
    </style>
</resources>
""")

w(RES + "/values-night/colors.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="app_bg">#111314</color>
</resources>
""")

w(RES + "/drawable/w_round.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FFFFFFFF" />
    <corners android:radius="22dp" />
</shape>
""")

w(RES + "/drawable/w_pill.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FFFFFFFF" />
    <corners android:radius="20dp" />
</shape>
""")

# DESK のウィジェットと同じ、壁紙が透ける半透明のカード
w(RES + "/drawable/w_glass.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#99101014" />
    <corners android:radius="24dp" />
    <stroke android:width="1dp" android:color="#1FFFFFFF" />
</shape>
""")

w(RES + "/drawable/ic_notify.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:fillType="evenOdd"
        android:pathData="M12,3C7.03,3 3,7.03 3,12s4.03,9 9,9 9,-4.03 9,-9 -4.03,-9 -9,-9zM12,6c-3.31,0 -6,2.69 -6,6s2.69,6 6,6 6,-2.69 6,-6 -2.69,-6 -6,-6z" />
</vector>
""")

w(RES + "/xml/calendar_widget_info.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/widget_calendar_desc"
    android:initialLayout="@layout/widget_calendar"
    android:minWidth="250dp"
    android:minHeight="250dp"
    android:minResizeWidth="180dp"
    android:minResizeHeight="180dp"
    android:resizeMode="horizontal|vertical"
    android:targetCellWidth="4"
    android:targetCellHeight="4"
    android:updatePeriodMillis="1800000"
    android:widgetCategory="home_screen" />
""")

w(RES + "/xml/pomodoro_widget_info.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/widget_pomodoro_desc"
    android:initialLayout="@layout/widget_pomo"
    android:minWidth="180dp"
    android:minHeight="110dp"
    android:minResizeWidth="180dp"
    android:minResizeHeight="110dp"
    android:resizeMode="horizontal|vertical"
    android:targetCellWidth="3"
    android:targetCellHeight="2"
    android:updatePeriodMillis="1800000"
    android:widgetCategory="home_screen" />
""")

def widget_info(name, desc, w_dp, h_dp, cw, ch):
    w(RES + "/xml/%s_widget_info.xml" % name,
      '<?xml version="1.0" encoding="utf-8"?>\n'
      '<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"\n'
      '    android:description="@string/widget_%s_desc"\n'
      '    android:initialLayout="@layout/widget_card"\n'
      '    android:minWidth="%ddp"\n'
      '    android:minHeight="%ddp"\n'
      '    android:minResizeWidth="110dp"\n'
      '    android:minResizeHeight="110dp"\n'
      '    android:resizeMode="horizontal|vertical"\n'
      '    android:targetCellWidth="%d"\n'
      '    android:targetCellHeight="%d"\n'
      '    android:updatePeriodMillis="1800000"\n'
      '    android:widgetCategory="home_screen" />\n' % (desc, w_dp, h_dp, cw, ch))


widget_info("timeline", "timeline", 250, 110, 4, 3)
widget_info("tasks", "tasks", 180, 110, 3, 3)
widget_info("focus", "focus", 110, 110, 2, 2)
widget_info("money", "money", 180, 110, 3, 2)
widget_info("detox", "detox", 180, 180, 3, 3)

w(RES + "/xml/day_widget_info.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/widget_day_desc"
    android:initialLayout="@layout/widget_day"
    android:minWidth="180dp"
    android:minHeight="250dp"
    android:minResizeWidth="110dp"
    android:minResizeHeight="150dp"
    android:resizeMode="horizontal|vertical"
    android:targetCellWidth="4"
    android:targetCellHeight="4"
    android:updatePeriodMillis="1800000"
    android:widgetCategory="home_screen" />
""")

# 余白と見出しの高さは、DayWidget.java の PAD・HEAD と合わせる
w(RES + "/layout/widget_day.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/root"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <ImageView
        android:id="@+id/bg"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:scaleType="fitXY"
        android:src="@drawable/w_round" />

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:orientation="vertical"
        android:padding="12dp">

        <LinearLayout
            android:layout_width="match_parent"
            android:layout_height="28dp"
            android:orientation="horizontal"
            android:paddingStart="4dp"
            android:paddingEnd="2dp">

            <TextView
                android:id="@+id/day_title"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:includeFontPadding="false"
                android:maxLines="1"
                android:text="今日の時間割"
                android:textColor="#1D2120"
                android:textSize="15dp"
                android:textStyle="bold" />

            <TextView
                android:id="@+id/day_right"
                android:layout_width="0dp"
                android:layout_height="wrap_content"
                android:layout_weight="1"
                android:ellipsize="end"
                android:gravity="end"
                android:includeFontPadding="false"
                android:maxLines="1"
                android:paddingStart="8dp"
                android:paddingTop="3dp"
                android:textSize="11dp" />
        </LinearLayout>

        <ImageView
            android:id="@+id/day_img"
            android:layout_width="match_parent"
            android:layout_height="0dp"
            android:layout_weight="1"
            android:scaleType="fitStart" />
    </LinearLayout>
</FrameLayout>
""")

w(RES + "/layout/widget_card.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/root"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <ImageView
        android:id="@+id/bg"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:scaleType="fitXY"
        android:src="@drawable/w_glass" />

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:orientation="vertical"
        android:padding="14dp">

        <LinearLayout
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:gravity="center_vertical"
            android:orientation="horizontal">

            <TextView
                android:id="@+id/w_label"
                android:layout_width="0dp"
                android:layout_height="wrap_content"
                android:layout_weight="1"
                android:maxLines="1"
                android:text="ConTodo"
                android:textSize="10sp"
                android:textStyle="bold" />

            <TextView
                android:id="@+id/w_right"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:maxLines="1"
                android:textSize="10sp" />
        </LinearLayout>

        <LinearLayout
            android:id="@+id/w_bigrow"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:gravity="bottom"
            android:orientation="horizontal"
            android:paddingTop="2dp">

            <TextView
                android:id="@+id/w_big"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:fontFamily="sans-serif-light"
                android:includeFontPadding="false"
                android:maxLines="1"
                android:textSize="32sp" />

            <TextView
                android:id="@+id/w_unit"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:paddingStart="4dp"
                android:paddingBottom="4dp"
                android:textSize="11sp" />
        </LinearLayout>

        <TextView
            android:id="@+id/w_body"
            android:layout_width="match_parent"
            android:layout_height="0dp"
            android:layout_weight="1"
            android:ellipsize="end"
            android:lineSpacingMultiplier="1.15"
            android:paddingTop="6dp"
            android:textSize="12sp" />

        <TextView
            android:id="@+id/w_foot"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:maxLines="1"
            android:paddingTop="4dp"
            android:textSize="10.5sp" />
    </LinearLayout>
</FrameLayout>
""")

# カレンダー：6週 x 7日のマスを並べる
weekdays = "".join(
    '        <TextView\n'
    '            android:id="@+id/wk%d"\n'
    '            android:layout_width="0dp"\n'
    '            android:layout_height="wrap_content"\n'
    '            android:layout_weight="1"\n'
    '            android:gravity="center"\n'
    '            android:text="%s"\n'
    '            android:textSize="10sp" />\n' % (i, d)
    for i, d in enumerate("日月火水木金土")
)
rows = ""
for r in range(6):
    cells = "".join(
        '        <TextView\n'
        '            android:id="@+id/c%d%d"\n'
        '            android:layout_width="0dp"\n'
        '            android:layout_height="match_parent"\n'
        '            android:layout_weight="1"\n'
        '            android:gravity="center"\n'
        '            android:includeFontPadding="false"\n'
        '            android:lineSpacingMultiplier="0.85"\n'
        '            android:maxLines="2"\n'
        '            android:textSize="11sp" />\n' % (r, c)
        for c in range(7)
    )
    rows += (
        '    <LinearLayout\n'
        '        android:layout_width="match_parent"\n'
        '        android:layout_height="0dp"\n'
        '        android:layout_weight="1"\n'
        '        android:orientation="horizontal">\n' + cells + '    </LinearLayout>\n'
    )

w(RES + "/layout/widget_calendar.xml",
  '<?xml version="1.0" encoding="utf-8"?>\n'
  '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"\n'
  '    android:id="@+id/root"\n'
  '    android:layout_width="match_parent"\n'
  '    android:layout_height="match_parent">\n'
  '\n'
  '    <ImageView\n'
  '        android:id="@+id/bg"\n'
  '        android:layout_width="match_parent"\n'
  '        android:layout_height="match_parent"\n'
  '        android:scaleType="fitXY"\n'
  '        android:src="@drawable/w_round" />\n'
  '\n'
  '    <LinearLayout\n'
  '        android:layout_width="match_parent"\n'
  '        android:layout_height="match_parent"\n'
  '        android:orientation="vertical"\n'
  '        android:padding="10dp">\n'
  '\n'
  '        <LinearLayout\n'
  '            android:layout_width="match_parent"\n'
  '            android:layout_height="wrap_content"\n'
  '            android:gravity="center_vertical"\n'
  '            android:orientation="horizontal">\n'
  '\n'
  '            <TextView\n'
  '                android:id="@+id/cal_title"\n'
  '                android:layout_width="0dp"\n'
  '                android:layout_height="wrap_content"\n'
  '                android:layout_weight="1"\n'
  '                android:paddingStart="4dp"\n'
  '                android:paddingTop="2dp"\n'
  '                android:paddingBottom="2dp"\n'
  '                android:text="ConTodo"\n'
  '                android:textSize="16sp"\n'
  '                android:textStyle="bold" />\n'
  '\n'
  '            <TextView\n'
  '                android:id="@+id/cal_prev"\n'
  '                android:layout_width="wrap_content"\n'
  '                android:layout_height="wrap_content"\n'
  '                android:paddingStart="12dp"\n'
  '                android:paddingEnd="12dp"\n'
  '                android:text="‹"\n'
  '                android:textSize="22sp" />\n'
  '\n'
  '            <TextView\n'
  '                android:id="@+id/cal_next"\n'
  '                android:layout_width="wrap_content"\n'
  '                android:layout_height="wrap_content"\n'
  '                android:paddingStart="12dp"\n'
  '                android:paddingEnd="8dp"\n'
  '                android:text="›"\n'
  '                android:textSize="22sp" />\n'
  '        </LinearLayout>\n'
  '\n'
  '        <LinearLayout\n'
  '            android:layout_width="match_parent"\n'
  '            android:layout_height="wrap_content"\n'
  '            android:orientation="horizontal">\n'
  + weekdays +
  '        </LinearLayout>\n'
  '\n'
  + rows +
  '\n'
  '    <TextView\n'
  '        android:id="@+id/cal_list"\n'
  '        android:layout_width="match_parent"\n'
  '        android:layout_height="wrap_content"\n'
  '        android:maxLines="4"\n'
  '        android:paddingStart="4dp"\n'
  '        android:paddingTop="6dp"\n'
  '        android:textSize="11sp" />\n'
  '    </LinearLayout>\n'
  '</FrameLayout>\n')

w(RES + "/layout/widget_pomo.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/root"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <ImageView
        android:id="@+id/bg"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:scaleType="fitXY"
        android:src="@drawable/w_round" />

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:gravity="center_vertical"
        android:orientation="horizontal"
        android:padding="14dp">

        <LinearLayout
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_weight="1"
            android:orientation="vertical">

            <TextView
                android:id="@+id/pomo_phase"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:letterSpacing="0.2"
                android:text="集中"
                android:textSize="12sp" />

            <FrameLayout
                android:layout_width="wrap_content"
                android:layout_height="wrap_content">

                <Chronometer
                    android:id="@+id/pomo_chrono"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:fontFamily="sans-serif-light"
                    android:includeFontPadding="false"
                    android:textSize="38sp" />

                <TextView
                    android:id="@+id/pomo_time"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:fontFamily="sans-serif-light"
                    android:includeFontPadding="false"
                    android:text="25:00"
                    android:textSize="38sp" />
            </FrameLayout>

            <TextView
                android:id="@+id/pomo_sub"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:paddingTop="2dp"
                android:text="今日 0回・0分"
                android:textSize="11sp" />
        </LinearLayout>

        <LinearLayout
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:gravity="center_horizontal"
            android:orientation="vertical">

            <TextView
                android:id="@+id/pomo_dots"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:paddingBottom="8dp"
                android:text="○ ○ ○ ○"
                android:textSize="11sp" />

            <FrameLayout
                android:id="@+id/pomo_btnbox"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content">

                <ImageView
                    android:id="@+id/pomo_btnbg"
                    android:layout_width="match_parent"
                    android:layout_height="match_parent"
                    android:scaleType="fitXY"
                    android:src="@drawable/w_pill" />

                <TextView
                    android:id="@+id/pomo_btn"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:paddingStart="16dp"
                    android:paddingTop="9dp"
                    android:paddingEnd="16dp"
                    android:paddingBottom="9dp"
                    android:text="▶ 始める"
                    android:textSize="13sp" />
            </FrameLayout>
        </LinearLayout>
    </LinearLayout>
</FrameLayout>
""")

# ---------------------------------------------------------------- icon
# ランチャーアイコンは、公開中のアプリのアイコンをそのまま使う
icon_path = os.path.join(ROOT, RES, "mipmap-xxxhdpi", "ic_launcher.png")
os.makedirs(os.path.dirname(icon_path), exist_ok=True)
try:
    urllib.request.urlretrieve("https://aji-daze.github.io/chakushu/icon-512.png", icon_path)
except Exception as e:  # ネットワークに失敗したときは無地のアイコンで代用
    print("icon download failed:", e)
    with open(icon_path, "wb") as f:
        f.write(base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="))

# ---------------------------------------------------------------- emulator test
w("emu.sh", r"""#!/bin/bash
# エミュレータ上で、インストール → 起動 → 画面撮影 までを試す
APK=app/build/outputs/apk/release/app-release.apk
{
  echo "=== device ==="
  adb shell getprop ro.build.version.release
  adb shell getprop ro.build.version.sdk
  echo "=== install ==="
  adb install -r "$APK" 2>&1
  echo "install exit: $?"
  adb shell pm list packages | grep contodo
  adb shell dumpsys package app.contodo | grep -E "versionName|versionCode|targetSdk|minSdk|flags=|signatures|Signing" | head -12
  # 通知の許可と「使用状況へのアクセス」を、設定画面を通さずに与える（実機ではユーザーが設定で許可する）
  adb shell pm grant app.contodo android.permission.POST_NOTIFICATIONS 2>&1
  adb shell appops set app.contodo GET_USAGE_STATS allow 2>&1
  adb shell appops get app.contodo GET_USAGE_STATS 2>&1
  echo "=== launch ==="
  adb shell monkey -p app.contodo -c android.intent.category.LAUNCHER 1 2>&1
} > emu.log 2>&1
sleep 30
adb exec-out screencap -p > shot-app.png
# 画面時間の画面（記録 → デトックス）を、本物のWebViewで開く
adb shell am start -n app.contodo/.MainActivity --es action usage > /dev/null 2>&1
sleep 20
adb exec-out screencap -p > shot-usage.png
# 画面時間の集計・予約・通知を一通り動かす（Selftest）
adb shell am start -n app.contodo/.MainActivity --es selftest 1 > /dev/null 2>&1
sleep 75
{
  echo "=== resumed activity ==="
  adb shell dumpsys activity activities | grep -iE "mResumedActivity|topResumedActivity" | head -3
  echo "=== widgets registered ==="
  adb shell dumpsys appwidget | grep -iE "contodo" | head -10
  echo "=== notifications ==="
  adb shell dumpsys notification --noredact | grep -E "pkg=app.contodo|android.title=|android.text=" | head -20
  echo "=== alarms ==="
  adb shell dumpsys alarm | grep -iE "app\.contodo" | head -20
} >> emu.log 2>&1
adb logcat -d -s ConTodo:V > detox.log 2>&1
# ウィジェットを描いた画像を取り出す（アプリの外部保存領域）
adb shell ls -la /sdcard/Android/data/app.contodo/files/ >> emu.log 2>&1
adb exec-out cat /sdcard/Android/data/app.contodo/files/cal-a.png > cal-a.png 2>/dev/null
adb exec-out cat /sdcard/Android/data/app.contodo/files/cal-b.png > cal-b.png 2>/dev/null
for k in 0 1 2 3 4 5; do adb exec-out cat /sdcard/Android/data/app.contodo/files/day-$k.png > day-$k.png 2>/dev/null; done
ls -la cal-a.png cal-b.png day-*.png >> emu.log 2>&1
adb logcat -d | grep -iE "AndroidRuntime|FATAL|app\.contodo|ConTodo|chromium.*(ERROR|Uncaught)" | tail -120 > crash.log

# ---- 目覚まし ----
# 画面の文字を探して押す
tap() {
  adb shell uiautomator dump /sdcard/u.xml > /dev/null 2>&1
  adb exec-out cat /sdcard/u.xml > u.xml
  python3 - "$1" <<'PY' > tap.txt
import re, sys
x = open("u.xml", encoding="utf-8", errors="replace").read()
m = re.search(r'text="' + re.escape(sys.argv[1]) + r'[^"]*"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
print((int(m[1]) + int(m[3])) // 2, (int(m[2]) + int(m[4])) // 2) if m else print("")
PY
  echo "tap $1 -> $(cat tap.txt)"
  [ -s tap.txt ] && [ -n "$(tr -d '\n' < tap.txt)" ] && adb shell input tap $(cat tap.txt)
}
state() {
  echo "service: $(adb shell dumpsys activity services app.contodo | grep -cE 'ServiceRecord.*WakeService') foreground: $(adb shell dumpsys activity services app.contodo | grep -E 'isForeground=true' | head -1)"
  echo "screen: $(adb shell dumpsys power | grep -E 'mWakefulness=' | head -1)"
  echo "top: $(adb shell dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' | head -1)"
  echo "player: $(adb shell dumpsys audio | grep -E 'USAGE_ALARM' | grep -E 'state:started' | tail -1)"
  echo "next alarm clock:"; adb shell dumpsys alarm | grep -A6 -iE "next alarm clock" | head -8
  adb shell dumpsys alarm | grep -E "app.contodo.WAKE" | head -6
}
{
  adb logcat -c
  adb shell am start -n app.contodo/.MainActivity --es action alarm > /dev/null 2>&1
  sleep 12
  adb exec-out screencap -p > shot-alarm.png
  # 本当にロックされた状態で試す（PINなしの試験機は、画面を消してもロックされない）
  adb shell locksettings set-pin 1234
  echo "=== armed ==="
  adb shell am start -n app.contodo/.MainActivity --es selftest wake
  sleep 6; state
  adb shell input keyevent 223
  sleep 4; echo "=== screen off ==="; state
  adb shell dumpsys window policy | grep -iE "showing=|mIsShowing|secure=" | head -5
  sleep 24; echo "=== ringing (locked) ==="; state
  adb exec-out screencap -p > shot-wake.png
  tap "スヌーズ"
  sleep 4; echo "=== snoozed ==="; state
  adb exec-out screencap -p > shot-dark.png
  adb shell dumpsys notification --noredact | grep -E "android.title=|android.text=" | head -8
  adb shell input keyevent 223
  sleep 62; echo "=== ringing again ==="; state
  tap "止める"
  sleep 4; echo "=== stopped ==="; state
  adb shell input keyevent 223; sleep 2; adb shell input keyevent 224; sleep 2
  echo "=== screen on again (WakeActivity should be gone) ==="; state
  adb exec-out screencap -p > shot-lock.png
  adb shell locksettings clear --old 1234
  echo "=== while using another app ==="
  adb shell input keyevent 224; adb shell wm dismiss-keyguard; sleep 2
  adb shell am start -n app.contodo/.MainActivity --es selftest wake > /dev/null
  sleep 5; adb shell am start -a android.settings.SETTINGS > /dev/null
  sleep 24; state
  adb exec-out screencap -p > shot-wake2.png
  adb shell am start -n app.contodo/.MainActivity > /dev/null
  sleep 5; tap "止める"; sleep 3; echo "=== stopped from app ==="; state
  adb logcat -d -s ConTodo:V AndroidRuntime:E
  echo "=== reboot ==="
  adb shell am start -n app.contodo/.MainActivity --es selftest wakeboot > /dev/null
  sleep 6; adb shell dumpsys alarm | grep -E "app.contodo.WAKE" | head -3
  adb reboot
  timeout 150 adb wait-for-device
  for k in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break; sleep 2; done
  sleep 20; echo "after boot:"; adb shell dumpsys alarm | grep -E "app.contodo.WAKE" | head -3
  adb logcat -d -s ConTodo:V AndroidRuntime:E | tail -20
} > wake.log 2>&1
echo "emulator test done"
""")

print("project written")
