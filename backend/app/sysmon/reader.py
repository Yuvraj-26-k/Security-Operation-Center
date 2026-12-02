import logging

import pywintypes
import win32evtlog

LOG_NAME = "Microsoft-Windows-Sysmon/Operational"
CHANNEL_NOT_FOUND = 15007
logger = logging.getLogger(__name__)


class SysmonReader:

    def __init__(self):
        self.seen = set()
        self.channel_warning_logged = False

    def read(self):

        try:
            handle = win32evtlog.EvtQuery(
                LOG_NAME,
                win32evtlog.EvtQueryReverseDirection,
                "*[System[(EventID=1)]]",
            )
        except pywintypes.error as error:
            if error.winerror != CHANNEL_NOT_FOUND:
                raise
            if not self.channel_warning_logged:
                logger.warning("Sysmon channel is unavailable. Live Sysmon collection is waiting.")
                self.channel_warning_logged = True
            return []
        self.channel_warning_logged = False

        events = []

        while True:

            try:
                batch = win32evtlog.EvtNext(
                    handle,
                    10,
                )
            except Exception:
                break

            if not batch:
                break

            for event in batch:

                xml = win32evtlog.EvtRender(
                    event,
                    win32evtlog.EvtRenderEventXml,
                )

                if xml in self.seen:
                    continue

                self.seen.add(xml)

                events.append(xml)

            break

        return events


reader = SysmonReader()