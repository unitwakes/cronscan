class Jobs {
  @Scheduled(cron = "0 0 3 * * MON-FRI", zone = "Europe/Paris")
  void a() {}
  @Scheduled(cron = "${jobs.cron}")
  void b() {}
  Trigger t = newTrigger().withSchedule(cronSchedule("0 15 10 ? * 6L")).build();
}
