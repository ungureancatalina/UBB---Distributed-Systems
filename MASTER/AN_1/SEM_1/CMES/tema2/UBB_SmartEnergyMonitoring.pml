/* ============================================================================
   Computational Models for Embedded Systems - Laboratory Assignment 02
   Task 02: Model checking with Promela / JSpin

   UBB Smart Energy Monitoring System
   (SDG 7 - Affordable and Clean Energy / UBB Goes Green)

   Team (group 244): Ungurean Catalina-Iuliana, Pulpa Bianca Gabriela,
                     Rista Bogdan

   Actors:
     Actor 1 - Smart Meter (SM)
     Actor 2 - Central Monitoring System (CMS)

   Signals (2 from each actor to the other one):
     CMS -> SM : configureMeter   - initialize the monitoring configuration
     CMS -> SM : requestReading   - ask for an electricity consumption reading
     SM -> CMS : configurationAck - confirm that the configuration is done
     SM -> CMS : readingReport    - return a measurement (NORMAL or HIGH)
   ============================================================================ */

/* ---------------------------- The signals --------------------------------- */
mtype = {
    configureMeter, requestReading,      /* CMS -> SM */
    configurationAck, readingReport,     /* SM -> CMS */
    NORMAL, HIGH,                        /* consumption levels */
    NONE                                 /* "no value" payload */
};

/* ------------------------ The communication channels ---------------------- */
chan cms_to_sm = [1] of { mtype };          /* CMS -> SM : signal          */
chan sm_to_cms = [1] of { mtype, mtype };   /* SM -> CMS : signal + value  */

/* ------------- Observable state, used by the LTL properties --------------- */
bool meterConfigured  = false;   /* SM : the configuration was completed      */
bool ackReceived      = false;   /* CMS: configurationAck was received        */
bool readingRequested = false;   /* CMS: a measurement was requested          */
bool reportReceived   = false;   /* CMS: the answer of the request arrived    */
bool alert            = false;   /* CMS: internal alert indicator             */
mtype lastReading     = NONE;    /* CMS: value of the last received report    */

/* --------------- Propositions used inside the LTL formulas ---------------- */
#define configAcked  (ackReceived)
#define reqSent      (readingRequested)
#define reportGot    (reportReceived)
#define alertOn      (alert)
#define lastHigh     (lastReading == HIGH)

/* ======================= Actor 1 : the Smart Meter ========================= */
proctype SmartMeter() {
    /* (1) initially the meter is not configured: wait for the command */
    cms_to_sm ? configureMeter;
    printf("SM : configureMeter received, configuring the meter...\n");
    meterConfigured = true;

    /* (2) confirm the configuration */
    sm_to_cms ! configurationAck, NONE;
    printf("SM : configurationAck sent.\n");

    /* (3) monitoring cycle: answer every measurement request */
    do
    :: cms_to_sm ? requestReading ->
           printf("SM : requestReading received, measuring...\n");
           if   /* the measured value is not known in advance */
           :: sm_to_cms ! readingReport, NORMAL;
              printf("SM : readingReport(NORMAL) sent.\n")
           :: sm_to_cms ! readingReport, HIGH;
              printf("SM : readingReport(HIGH) sent.\n")
           fi
    od
}

/* ================ Actor 2 : the Central Monitoring System ================== */
proctype CentralMonitoringSystem() {
    mtype value;

    /* (1) configure the smart meter */
    cms_to_sm ! configureMeter;
    printf("CMS: configureMeter sent.\n");

    /* (2) no reading may be requested before this confirmation arrives */
    sm_to_cms ? configurationAck, _;
    ackReceived = true;
    printf("CMS: configurationAck received, the meter is configured.\n");

    /* (3) monitoring cycle, repeated without a new configuration */
    do
    :: d_step { readingRequested = true; reportReceived = false };
       cms_to_sm ! requestReading;
       printf("CMS: requestReading sent.\n");

       sm_to_cms ? readingReport, value;

       /* analyse the report: HIGH turns the alert indicator on,
          NORMAL turns it off (the indicator shows the last reading) */
       if
       :: value == HIGH ->
              d_step { lastReading = HIGH; reportReceived = true; alert = true };
              printf("CMS: readingReport(HIGH) received -> ALERT activated.\n")
       :: else ->
              d_step { lastReading = NORMAL; reportReceived = true; alert = false };
              printf("CMS: readingReport(NORMAL) received -> no alert.\n")
       fi
    od
}

/* ================================ Start =================================== */
init {
    atomic {
        run SmartMeter();
        run CentralMonitoringSystem()
    }
}

/* ============================================================================
   THE 3 LTL FORMULAS (type them in the LTL field of JSpin, one at a time)

   P1 - Correct ordering and eventual configuration acknowledgement:
        "The Central Monitoring System never requests a reading before the
         configuration has been acknowledged; acknowledgement eventually occurs."

        [] (!reqSent U configAcked)

   P2 - Liveness / response:
        "Every requested measurement is eventually answered by a report."

        [] (reqSent -> <> reportGot)

   P3 - Safety / correct processing of the report:
        "The alert indicator is active only when the last received report
         was a HIGH consumption reading."

        [] (alertOn -> lastHigh)
   ============================================================================ */

/* The same three properties for the command line version of Spin.
   Uncomment ONE of them at a time, then run:  spin -a UBB_SmartEnergyMonitoring.pml

ltl p1 { [] (!reqSent U configAcked) }
ltl p2 { [] (reqSent -> <> reportGot) }
ltl p3 { [] (alertOn -> lastHigh) }
*/
