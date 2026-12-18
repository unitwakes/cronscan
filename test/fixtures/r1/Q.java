Trigger t = newTrigger().withSchedule(cronSchedule("0 0 9 ? * MON").inTimeZone(TimeZone.getTimeZone("America/Chicago"))).build();
@Scheduled(cron = "not valid")
void x() {}
