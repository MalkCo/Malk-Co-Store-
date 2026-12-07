خطوات الإعداد (مرة واحدة)
1) أنشئ مستودعًا عامًا (Public) على GitHub وارفع كل هذه الملفات مع الحفاظ على المجلد .github/workflows
2) Settings > Secrets and variables > Actions > New repository secret، وأضف ثلاثة أسرار:
   AE_APP_KEY  و  AE_APP_SECRET  و  AE_TRACKING_ID
3) Settings > Pages > Source: Deploy from a branch > main / (root)
4) تبويب Actions > "تحديث المنتجات" > Run workflow (لتعبئة المنتجات أول مرة)
5) بعد دقيقة افتح الرابط: https://USERNAME.github.io/REPO/
بعدها يتحدث المتجر يوميًا تلقائيًا.
لتغيير الفئات عدّل القائمة CATEGORIES في fetch_products.py
