public class A {
  @Scheduled(cron = "0 0 1 * * ?", zone = "UTC") // zone = "Asia/Tokyo")
  void a() { foo("x)"); }
  @Scheduled(cron = "0 0 2 * * ?") void b() {}
  @Scheduled(fixedDelay = 1000, initialDelay = 5, cron = "0 0 3 * * ?")
  void c() {}
  // @Scheduled(cron = "0 0 4 * * ?")
  /* @Scheduled(cron = "0 0 5 * * ?") */
  String s = "@Scheduled(cron = \"0 0 6 * * ?\")";
  @Scheduled(cron = "0 0 7 * * ?", zone = "Europe/Rome", fixedRate=3)
  void d() {}
}
