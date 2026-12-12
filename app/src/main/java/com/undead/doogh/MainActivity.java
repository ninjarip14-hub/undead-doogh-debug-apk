package com.undead.doogh;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.graphics.Color;

public class MainActivity extends Activity {
    private EditText tokenInput;
    private TextView status;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().getDecorView().setSystemUiVisibility(0);
        getWindow().setStatusBarColor(Color.rgb(10,10,10));
        getWindow().setNavigationBarColor(Color.rgb(10,10,10));

        SharedPreferences prefs = getSharedPreferences("doogh", MODE_PRIVATE);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(28, 48, 28, 24);
        root.setBackgroundColor(Color.rgb(10,10,10));

        TextView title = new TextView(this);
        title.setText("UNDEAD — دبه دوغ");
        title.setTextColor(Color.WHITE);
        title.setTextSize(27);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        TextView subtitle = new TextView(this);
        subtitle.setText("ربات تلگرام | اجرای پس‌زمینه");
        subtitle.setTextColor(Color.rgb(130,210,170));
        subtitle.setTextSize(15);
        subtitle.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
        sp.setMargins(0, 10, 0, 32);
        root.addView(subtitle, sp);

        TextView label = new TextView(this);
        label.setText("توکن ربات تلگرام");
        label.setTextColor(Color.WHITE);
        label.setTextSize(16);
        root.addView(label);

        tokenInput = new EditText(this);
        tokenInput.setSingleLine(true);
        tokenInput.setHint("توکن دریافتی از BotFather");
        tokenInput.setHintTextColor(Color.GRAY);
        tokenInput.setTextColor(Color.WHITE);
        tokenInput.setInputType(129);
        tokenInput.setText(prefs.getString("token", ""));
        LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(-1, -2);
        ip.setMargins(0, 8, 0, 18);
        root.addView(tokenInput, ip);

        Button start = new Button(this);
        start.setText("▶  شروع ربات");
        root.addView(start, new LinearLayout.LayoutParams(-1, -2));

        Button stop = new Button(this);
        stop.setText("■  توقف ربات");
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, -2);
        bp.setMargins(0, 12, 0, 0);
        root.addView(stop, bp);

        status = new TextView(this);
        status.setText("وضعیت: آماده");
        status.setTextColor(Color.rgb(130,210,170));
        status.setTextSize(15);
        status.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(-1, -2);
        tp.setMargins(0, 28, 0, 0);
        root.addView(status, tp);

        TextView note = new TextView(this);
        note.setText("برای ادامه فعالیت در پس‌زمینه، اعلان دائمی ربات را روشن نگه دارید. اگر گوشی سرویس را به‌دلیل مدیریت باتری متوقف کرد، محدودیت باتری این برنامه را در تنظیمات گوشی کاهش دهید.");
        note.setTextColor(Color.LTGRAY);
        note.setTextSize(13);
        LinearLayout.LayoutParams np = new LinearLayout.LayoutParams(-1, -2);
        np.setMargins(0, 24, 0, 0);
        root.addView(note, np);

        start.setOnClickListener(v -> startBot());
        stop.setOnClickListener(v -> stopBot());
        setContentView(root);

        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 100);
        }
    }

    private void startBot() {
        String token = tokenInput.getText().toString().trim();
        if (token.isEmpty() || !token.contains(":")) {
            status.setText("وضعیت: توکن معتبر وارد کن");
            return;
        }
        getSharedPreferences("doogh", MODE_PRIVATE).edit().putString("token", token).apply();
        Intent intent = new Intent(this, BotService.class);
        intent.putExtra("token", token);
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent);
        else startService(intent);
        status.setText("وضعیت: درخواست روشن شدن ارسال شد");
    }

    private void stopBot() {
        stopService(new Intent(this, BotService.class));
        status.setText("وضعیت: درخواست توقف ارسال شد");
    }
}
