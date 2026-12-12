package com.undead.doogh;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;
import android.util.Log;

import com.chaquo.python.PyException;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

public class BotService extends Service {
    private static final String CHANNEL = "doogh_bot_service";
    private static final int NOTIFICATION_ID = 7311;
    private static final String TAG = "DooghBotService";

    @Override public void onCreate() {
        super.onCreate();
        createChannel();
    }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        String token = intent != null ? intent.getStringExtra("token") : null;
        if (token == null || token.isEmpty()) {
            token = getSharedPreferences("doogh", MODE_PRIVATE).getString("token", "");
        }

        Intent open = new Intent(this, MainActivity.class);
        PendingIntent pi = PendingIntent.getActivity(
            this, 0, open,
            PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0)
        );
        Notification.Builder builder = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, CHANNEL)
            : new Notification.Builder(this);
        Notification notification = builder
            .setContentTitle("UNDEAD — دبه دوغ")
            .setContentText("ربات در پس‌زمینه فعال است")
            .setSmallIcon(android.R.drawable.stat_notify_sync)
            .setOngoing(true)
            .setContentIntent(pi)
            .build();

        startForeground(NOTIFICATION_ID, notification);

        if (token == null || !token.contains(":")) {
            Log.e(TAG, "Bot token is missing or invalid");
            stopSelf();
            return START_NOT_STICKY;
        }

        try {
            if (!Python.isStarted()) {
                Python.start(new AndroidPlatform(this));
            }
            Python.getInstance().getModule("android_runner")
                .callAttr("start", token, getFilesDir().getAbsolutePath());
        } catch (PyException e) {
            Log.e(TAG, "Unable to start Python bot", e);
            stopSelf();
            return START_NOT_STICKY;
        } catch (Exception e) {
            Log.e(TAG, "Unable to start bot service", e);
            stopSelf();
            return START_NOT_STICKY;
        }
        return START_STICKY;
    }

    @Override public void onDestroy() {
        try {
            if (Python.isStarted()) {
                Python.getInstance().getModule("android_runner").callAttr("stop");
            }
        } catch (Exception e) {
            Log.w(TAG, "Error stopping Python worker", e);
        }
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent intent) { return null; }

    private void createChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel channel = new NotificationChannel(
                CHANNEL, "وضعیت ربات دبه دوغ", NotificationManager.IMPORTANCE_LOW
            );
            channel.setDescription("اعلان دائمی برای اجرای ربات در پس‌زمینه");
            getSystemService(NotificationManager.class).createNotificationChannel(channel);
        }
    }
}
