## Figure 3.1: System-wide use cases and external actors

```plantuml
@startuml
skinparam shadowing false

left to right direction
skinparam nodesep 18
skinparam ranksep 32

rectangle "ValiGuard AI" as SYS {
    rectangle "Host and access" as H {
        usecase "UC-01\nPrepare the Node Host" as U1
        usecase "UC-02\nConfigure and Verify a\nNode" as U2
        usecase "UC-03\nReport Service and Feed\nHealth" as U3
        usecase "UC-16\nAuthenticate a Wallet\nSession" as U16
        usecase "UC-21\nRetrieve Account and\nValidator Details" as U21
        usecase "UC-23\nLaunch an Isolated\nMonitoring Session" as U23
    }
    rectangle "Observation" as I {
        usecase "UC-04\nCollect Network\nObservations" as U4
        usecase "UC-05\nDecode Asset Movements" as U5
        usecase "UC-06\nReconcile and Persist\nMovements" as U6
    }
    rectangle "Assessment" as R {
        usecase "UC-07\nExtract Asset-Specific\nFeatures" as U7
        usecase "UC-08\nScore Movements and\nRecover Missing Results" as U8
        usecase "UC-09\nManage Automatic Alerts" as U9
        usecase "UC-10\nClassify Risk Severity" as U10
        usecase "UC-11\nPreserve Assessment\nEvidence" as U11
    }
    rectangle "Review" as V {
        usecase "UC-12\nReview the Movement Feed" as U12
        usecase "UC-13\nMonitor Validator\nOperations" as U13
        usecase "UC-14\nAnalyze Traffic and Risk" as U14
        usecase "UC-15\nInvestigate Alert\nHistory" as U15
        usecase "UC-18\nResolve Selected Alerts" as U18
    }
    rectangle "Client services" as K {
        usecase "UC-17\nRecord a Manual Alert" as U17
        usecase "UC-19\nAssess Submitted\nTransactions" as U19
        usecase "UC-20\nDistribute Committed\nEvents" as U20
        usecase "UC-22\nRelay a Signed\nTransaction" as U22
    }
}
actor "Operator or visitor" as AH
actor "QIE providers" as AI
actor "Analyst" as AR
actor "Reviewer or operator" as AV
actor "API client" as AK
actor "Wallet signer" as Wallet
actor "Webhook receiver" as Receiver

U1 -[hidden]down-> U3
U3 -[hidden]down-> U21
U2 -[hidden]down-> U16
U16 -[hidden]down-> U23
U4 -[hidden]down-> U6
U7 -[hidden]down-> U9
U9 -[hidden]down-> U11
U8 -[hidden]down-> U10
U12 -[hidden]down-> U14
U14 -[hidden]down-> U18
U13 -[hidden]down-> U15
U17 -[hidden]down-> U20
U19 -[hidden]down-> U22
AH --> H : uses
AI --> I : supply evidence
AR --> R : examines
AV --> V : reviews
AK --> K : exchanges data
Wallet --> H : signs
K --> Receiver : alerts
@enduml
```

## Figure 3.2: UC-01: Prepare the Node Host

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Validator operator" as A
actor "Deployment host" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-01\nPrepare the Node Host" as U
    usecase "Check native\nprerequisites" as P
    usecase "Inspect deployment\nplan" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Requests setup
B --> U : Supplies capacity and platform
@enduml
```

## Figure 3.3: UC-02: Configure and Verify a Node

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Validator operator" as A
actor "QIE endpoint" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-02\nConfigure and Verify a\nNode" as U
    usecase "Check endpoint\nreadiness" as P
    usecase "Read setup report" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Selects deployment options
B --> U : Reports height and sync
@enduml
```

## Figure 3.4: UC-03: Report Service and Feed Health

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Visitor" as A
actor "QIE provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-03\nReport Service and Feed\nHealth" as U
    usecase "Read source\navailability" as P
    usecase "Interpret node\nreadiness" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Requests public status
B --> U : Returns available telemetry
@enduml
```

## Figure 3.5: UC-04: Collect Network Observations

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "QIE provider" as A
actor "Validator operator" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-04\nCollect Network\nObservations" as U
    usecase "Collect execution\nevidence" as P
    usecase "Check observation\ncoverage" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Supplies chain activity
B --> U : Selects enabled feeds
@enduml
```

## Figure 3.6: UC-05: Decode Asset Movements

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "QIE provider" as A
actor "Token contract" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-05\nDecode Asset Movements" as U
    usecase "Resolve asset\nprecision" as P
    usecase "Identify individual\ntransfers" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Supplies transaction data
B --> U : Provides token metadata
@enduml
```

## Figure 3.7: UC-06: Reconcile and Persist Movements

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "QIE provider" as A
actor "Security analyst" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-06\nReconcile and Persist\nMovements" as U
    usecase "Merge material changes" as P
    usecase "Follow a movement" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Updates execution evidence
B --> U : Needs stable identifiers
@enduml
```

## Figure 3.8: UC-07: Extract Asset-Specific Features

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Security analyst" as A
actor "QIE provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-07\nExtract Asset-Specific\nFeatures" as U
    usecase "Select eligible\nhistory" as P
    usecase "Inspect reference\nevidence" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Needs an asset comparison
B --> U : Supplies parties and time
@enduml
```

## Figure 3.9: UC-08: Score Movements and Recover Missing Results

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Security analyst" as A
actor "QIE provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-08\nScore Movements and\nRecover Missing Results" as U
    usecase "Retry unavailable\nassessments" as P
    usecase "Read assessment status" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Requests a risk assessment
B --> U : Supplies movement context
@enduml
```

## Figure 3.10: UC-09: Manage Automatic Alerts

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Validator operator" as A
actor "Security analyst" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-09\nManage Automatic Alerts" as U
    usecase "Match the automatic\nreport" as P
    usecase "Inspect alert state" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Reviews automatic findings
B --> U : Checks the original trigger
@enduml
```

## Figure 3.11: UC-10: Classify Risk Severity

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Security analyst" as A
actor "Validator operator" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-10\nClassify Risk Severity" as U
    usecase "Apply tier boundaries" as P
    usecase "Read the flag" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Needs comparable risk tiers
B --> U : Interprets priority
@enduml
```

## Figure 3.12: UC-11: Preserve Assessment Evidence

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Security auditor" as A
actor "Validator operator" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-11\nPreserve Assessment\nEvidence" as U
    usecase "Retain the first\ntrigger" as P
    usecase "Retrieve saved\nfeatures" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Examines an earlier decision
B --> U : Compares the latest reason
@enduml
```

## Figure 3.13: UC-12: Review the Movement Feed

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Signed-in reviewer" as A
actor "QIE provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-12\nReview the Movement Feed" as U
    usecase "Open movement details" as P
    usecase "Resume current\nactivity" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Browses recent activity
B --> U : Supplies later outcomes
@enduml
```

## Figure 3.14: UC-13: Monitor Validator Operations

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Validator operator" as A
actor "Consensus provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-13\nMonitor Validator\nOperations" as U
    usecase "Read validator\nstatistics" as P
    usecase "Compare operating\nsignals" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Checks operating conditions
B --> U : Returns validator power
@enduml
```

## Figure 3.15: UC-14: Analyze Traffic and Risk

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Signed-in analyst" as A
actor "QIE provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-14\nAnalyze Traffic and Risk" as U
    usecase "Group parent\ntransactions" as P
    usecase "Inspect route and\ntiming data" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Requests analytics
B --> U : Supplies registry context
@enduml
```

## Figure 3.16: UC-15: Investigate Alert History

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Signed-in reviewer" as A
actor "Validator operator" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-15\nInvestigate Alert\nHistory" as U
    usecase "Validate report\nfilters" as P
    usecase "Compare trigger and\nmodel" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Searches reports
B --> U : Examines review status
@enduml
```

## Figure 3.17: UC-16: Authenticate a Wallet Session

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Wallet holder" as A
actor "Wallet signer" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-16\nAuthenticate a Wallet\nSession" as U
    usecase "Verify the challenge" as P
    usecase "Read session\npermissions" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Requests access
B --> U : Signs the issued message
@enduml
```

## Figure 3.18: UC-17: Record a Manual Alert

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Authenticated reporter" as A
actor "Security analyst" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-17\nRecord a Manual Alert" as U
    usecase "Attach a movement" as P
    usecase "Review the submitted\nreason" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Submits a concern
B --> U : Inspects the report
@enduml
```

## Figure 3.19: UC-18: Resolve Selected Alerts

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Authorized operator" as A
actor "Signed-in reviewer" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-18\nResolve Selected Alerts" as U
    usecase "Check operator\npermission" as P
    usecase "Refresh review status" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Selects open reports
U --> B : Announces closure
@enduml
```

## Figure 3.20: UC-19: Assess Submitted Transactions

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Authenticated API\nclient" as A
actor "Security analyst" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-19\nAssess Submitted\nTransactions" as U
    usecase "Check hash uniqueness" as P
    usecase "Read an advisory\ndecision" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Submits transaction evidence
B --> U : Retrieves the result
@enduml
```

## Figure 3.21: UC-20: Distribute Committed Events

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Dashboard subscriber" as A
actor "Webhook receiver" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-20\nDistribute Committed\nEvents" as U
    usecase "Check subscriber\neligibility" as P
    usecase "Receive committed\nchanges" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Opens a live session
U --> B : Sends alert notifications
@enduml
```

## Figure 3.22: UC-21: Retrieve Account and Validator Details

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Account viewer" as A
actor "QIE provider" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-21\nRetrieve Account and\nValidator Details" as U
    usecase "Select the lookup\npolicy" as P
    usecase "Inspect available\ndetails" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Requests an address lookup
B --> U : Returns account or validator\ndata
@enduml
```

## Figure 3.23: UC-22: Relay a Signed Transaction

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Authenticated client" as A
actor "QIE EVM node" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-22\nRelay a Signed\nTransaction" as U
    usecase "Check the envelope" as P
    usecase "Inspect the provider\nresult" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Supplies signed bytes
B --> U : Returns submission status
@enduml
```

## Figure 3.24: UC-23: Launch an Isolated Monitoring Session

```plantuml
@startuml
skinparam shadowing false

left to right direction

actor "Deployment operator" as A
actor "Application host" as B
rectangle "ValiGuard AI" as VG {
    usecase "UC-23\nLaunch an Isolated\nMonitoring Session" as U
    usecase "Check database\nseparation" as P
    usecase "Verify service\nreadiness" as R
}

U ..> P : involves
U ..> R : supports
A --> U : Chooses the runtime mode
B --> U : Runs selected services
@enduml
```

## Figure 4.1: Layered architecture of ValiGuard AI

```plantuml
@startuml
skinparam shadowing false

skinparam componentStyle rectangle

package "External sources" as Ext {
    rectangle "Tendermint, EVM, explorer\nand Cosmos REST" as Net
}
package "Ingestion and orchestration" as Ops {
    component "Setup CLI" as Setup
    component "Node manager" as Node
    component "Pending readers and chain\nloop" as Worker
}
package "Application and API" as Core {
    component "Shared scoring service" as Score
    component "Socket manager" as Events
    component "Flask and wallet\nauthentication" as API
}
package "AI intelligence" as ML {
    component "Anomaly model" as Model
    component "Isolation Forest" as Detect
    component "Asset history and\nwatchlist" as Features
}
package "Persistence" as Data {
    database "SQLAlchemy with\nPostgreSQL or SQLite" as Store
}
package "Presentation" as View {
    component "Next.js console and\nmovement details" as Web
}
rectangle "Optional webhook" as Hook

Setup --> Node : sync checks
Node --> Worker : observations
API --> Score : submitted movements
Model --> Detect
Model --> Features
Net --> Node : chain evidence
Worker --> Score : movements
Score --> Model : feature context
Score --> Store : atomic write
Store --> API : history
API --> Web : query results
Score --> Events : after commit
Events --> Web : updates
Score ..> Hook : committed alert callback
@enduml
```

## Figure 4.2: Application entities, keys, and cardinalities

```plantuml
@startuml
skinparam shadowing false

hide circle
skinparam linetype ortho

entity bridges {
    id : int <<PK>>
    --
    address : varchar(255) <<UK>>
    chain_name : varchar(50)
    status : BridgeStatus
    created_at : datetime
    last_verified_at : datetime
}

entity transactions {
    id : int <<PK>>
    --
    tx_hash : varchar(255) <<UK>>
    bridge_id : int <<FK>>
    source_chain : varchar(50)
    destination_chain : varchar(50)
    value : float
    asset_symbol : varchar(50)
    asset_address : varchar(255)
    sender : varchar(255)
    receiver : varchar(255)
    timestamp : datetime
    status : TransactionStatus
    anomaly_score : float
    is_flagged : boolean
    created_at : datetime
    updated_at : datetime
}

entity anomaly_detections {
    id : int <<PK>>
    --
    transaction_id : int <<FK>>
    anomaly_score : float
    confidence : float
    features_used : json
    model_version : varchar(50)
    detected_at : datetime
    severity : SeverityLevel
    reason : varchar(500)
    created_at : datetime
    updated_at : datetime
}

entity alerts {
    id : int <<PK>>
    --
    transaction_id : int <<FK>>
    alert_type : AlertType
    severity : SeverityLevel
    message : varchar(500)
    is_resolved : boolean
    created_at : datetime
    resolved_at : datetime
    updated_at : datetime
}

entity validators {
    id : int <<PK>>
    --
    address : varchar(255) <<UK>>
    name : varchar(255)
    stake_amount : float
    uptime_percentage : float
    is_active : boolean
    joined_at : datetime
    created_at : datetime
    updated_at : datetime
}

bridges |o..o{ transactions : identifies
transactions ||..o{ anomaly_detections : has
transactions ||..o{ alerts : has
@enduml
```

## Figure 4.3: Level 0 data flow diagram

```plantuml
@startuml
skinparam shadowing false

left to right direction

rectangle "Validator operator or\nauditor" as Operator
usecase "0. ValiGuard AI" as System
rectangle "QIE node and network data\nproviders" as Node
rectangle "Browser wallet" as Wallet
rectangle "Webhook receiver" as Receiver

Operator --> System : options, queries, reports and\nsigned payloads
System --> Operator : source health, movement history\nand alert reasons
System --> Receiver : optional alert notification
System --> Node : RPC requests or signed\nsubmissions
Node --> System : pending movements, blocks,\noutcomes, status
System --> Wallet : challenge message
Wallet --> System : signed challenge
@enduml
```

## Figure 4.4: Level 1 decomposition of monitoring and review

```plantuml
@startuml
skinparam shadowing false

rectangle "Operator or client" as U
usecase "1.0 Establish session" as P1
rectangle "Wallet" as W
usecase "5.0 Serve queries and\ndecisions" as P5
usecase "2.0 Prepare and check\nnode" as P2
rectangle "QIE providers" as Q
rectangle "Operator or client" as R
usecase "3.0 Normalize\nobservations" as P3
database "D1 Checkpoints" as D1
database "D3 Application data" as D3
usecase "4.0 Reconcile and assess" as P4
database "D2 Detector" as D2
database "D4 Histories" as D4
usecase "6.0 Distribute events" as P6
rectangle "Webhook receiver" as H

U --> P1 : address
P1 --> W : challenge
W --> P1 : signature
P1 --> P5 : claims
U --> P2 : settings
P2 --> Q : probe
Q --> P2 : status
P2 --> R : readiness
Q --> P3 : chain observations
P3 <--> D1 : heights
P3 --> D3 : registries
P3 --> P4 : movements
D2 --> P4 : model
P4 <--> D4 : asset samples
P4 <--> D3 : records and scores
U --> P5 : queries and actions
P5 --> P4 : submitted movements
P5 <--> Q : submissions and results
P5 <--> D3 : records and decisions
P5 --> R : results
P4 --> P6 : accepted updates
P5 --> P6 : review changes
P6 --> R : events
P6 --> H : alerts
@enduml
```

## Figure 4.5: Class responsibilities and persistent associations

```plantuml
@startuml
skinparam shadowing false

hide empty members
skinparam classAttributeIconSize 0

class QIESetupManager {
    + resolve_target()
    + run_full_setup()
    + check_local_sync()
    + check_remote_sync()
}

class QIENodeManager {
    + rpc_call()
    + evm_rpc_call()
    + check_node_health()
    + wait_for_sync()
}

class IngestionWorker {
    + run()
    + poll_once()
    + process_raw_transaction()
    + recover_unscored_transactions()
}

class DatabaseManager {
    + get_session()
}

class AnomalyModel {
    + score(transaction)
    + hydrate_from_transactions()
    + is_loaded()
}

class FeatureExtractor {
    + extract_features()
    + compare_volume()
}

class BaseAnomalyDetector {
    + load()
    + predict_raw()
    + get_metadata()
}

class WalletWatchlist {
    + match_transaction()
}

class SocketManager {
    + emit_transaction()
    + emit_alert()
}

class IsolationForestDetector
class GraphDetectorAdapter
class Bridge
class Transaction
class AnomalyDetection
class Alert
class Validator

QIESetupManager ..> QIENodeManager : verifies
IngestionWorker --> QIENodeManager : polls
IngestionWorker --> DatabaseManager : uses
IngestionWorker --> AnomalyModel : evaluates
IngestionWorker ..> SocketManager : notifies
AnomalyModel --> FeatureExtractor : selects
AnomalyModel --> WalletWatchlist : checks
AnomalyModel --> BaseAnomalyDetector : invokes
BaseAnomalyDetector <|-- IsolationForestDetector
BaseAnomalyDetector <|-- GraphDetectorAdapter
DatabaseManager ..> Bridge : maps
DatabaseManager ..> Validator : maps
DatabaseManager ..> Transaction : maps
DatabaseManager ..> AnomalyDetection : maps
DatabaseManager ..> Alert : maps
Bridge "0..1" -- "0..*" Transaction : identifies
Transaction "1" -- "0..*" AnomalyDetection : has
Transaction "1" -- "0..*" Alert : has
@enduml
```

## Figure 4.6: AD-01: Prepare the Node Host

```plantuml
@startuml
skinparam shadowing false

start
:Read CLI options;
:Resolve target;
if (Preview only?) then (Yes)
    :Return selected target;
else (No)
    if (Native target?) then (Yes)
        :Check cores, RAM, and disk;
        if (Capacity sufficient?) then (Yes)
            :Install and verify qied;
            :Report preparation result;
        else (No)
            :Stop with resource failure;
        endif
    else (No)
        :Pass target to runtime checks;
    endif
endif
stop
@enduml
```

## Figure 4.7: AD-02: Configure and Verify a Node

```plantuml
@startuml
skinparam shadowing false

start
:Read selected target;
if (Remote endpoint?) then (Yes)
    :Probe configured URL;
else (No)
    :Prepare configuration for target;
    if (Preparation successful?) then (No)
        :Report setup failure;
        stop
    else (Yes)
    endif
    if (Start requested?) then (No)
        :Report preparation only;
        stop
    else (Yes)
    endif
    :Start service;
    if (Start succeeded?) then (No)
        :Report setup failure;
        stop
    else (Yes)
    endif
    if (Wait enabled?) then (No)
        :Report startup only;
        stop
    else (Yes)
        :Check loopback with retry limit;
    endif
endif
:Return observed sync result;
stop
@enduml
```

## Figure 4.8: AD-03: Report Service and Feed Health

```plantuml
@startuml
skinparam shadowing false

start
:Receive public request;
if (Cached telemetry current?) then (Yes)
    :Read cached observation;
else (No)
    :Probe enabled interfaces;
    if (Height available?) then (Yes)
        :Retain reported height;
    else (No)
        :Record missing height;
    endif
    if (Explicit sync evidence?) then (Yes)
        :Record sync state;
    else (No)
        :Mark sync unknown;
    endif
endif
:Attach model and feed status;
:Return health response;
stop
@enduml
```

## Figure 4.9: AD-04: Collect Network Observations

```plantuml
@startuml
skinparam shadowing false

start
:Start enabled readers;
:Run enabled streams concurrently;
fork
    -> Tendermint;
    :Read unconfirmed entries;
    :Publish source health;
    :Submit eligible pending observations;
fork again
    -> EVM;
    :Read pending EVM block;
    if (Eligible objects present?) then (No)
        :Check pending pool fallback;
    else (Yes)
    endif
    :Publish source health;
    :Submit eligible pending observations;
fork again
    -> Chain;
    :Read blocks and receipts;
    if (Evidence complete or deferral limit\nreached?) then (No)
        :Defer height;
    else (Yes)
        :Process snapshot and movements;
        :Advance completed height;
    endif
end merge
stop
@enduml
```

## Figure 4.10: AD-05: Decode Asset Movements

```plantuml
@startuml
skinparam shadowing false

start
:Derive parent identity;
switch (Message family?)
case (Cosmos)
    :Decode supported bank and IBC\nmessages;
case (Opaque)
    :Preserve opaque identity;
case (EVM)
    :Read native value;
    if (Successful receipt?) then (No)
        :Keep available parent evidence;
    else (Yes)
        :Validate transfer logs;
        :Resolve contract and units;
        if (Precision known?) then (Yes)
            :Scale amount;
        else (No)
            :Leave quantity unknown;
        endif
    endif
endswitch
:Assign movement keys;
stop
@enduml
```

## Figure 4.11: AD-06: Reconcile and Persist Movements

```plantuml
@startuml
skinparam shadowing false

start
:Acquire ingestion lock;
:Find movement by key;
if (New or richer evidence?) then (No)
    :Ignore duplicate or stale state;
else (Yes)
    if (Bare key needed for native value?) then (Yes)
        :Rekey existing token in session;
    else (No)
    endif
    :Stage movement and assessment;
    if (Commit successful?) then (No)
        :Roll back and suppress events;
    else (Yes)
        :Align renamed history entry;
        :Publish committed update;
    endif
endif
:Release lock;
stop
@enduml
```

## Figure 4.12: AD-07: Extract Asset-Specific Features

```plantuml
@startuml
skinparam shadowing false

start
:Select asset extractor;
:Exclude later and matching\nobservations;
:Count prior positive amounts;
if (At least ten values?) then (Yes)
    :Use percentile reference;
    :Scale by percentile;
else (No)
    if (Any prior values?) then (Yes)
        :Use median for explanation;
    else (No)
        :Record empty baseline;
    endif
    :Apply startup transform;
endif
:Compute sender and time features;
:Store current observation once;
:Return vector and evidence;
stop
@enduml
```

## Figure 4.13: AD-08: Score Movements and Recover Missing Results

```plantuml
@startuml
skinparam shadowing false

start
:Read movement context;
repeat
    if (Detector ready?) then (Yes)
        :Evaluate feature vector;
        if (Valid result?) then (Yes)
            :Scale risk for traffic;
            :Apply amount and wallet rules;
            :Bound and explain score;
            stop
        else (No)
        endif
    else (No)
    endif
    if (Prior score available?) then (Yes)
        :Preserve valid evidence;
        stop
    else (No)
        :Store unscored movement;
    endif
    backward :Retry the stored movement;
repeat while (Recovery cycle ready?) is (Yes) not (No)
:Leave eligible for next cycle;
stop
@enduml
```

## Figure 4.14: AD-09: Manage Automatic Alerts

```plantuml
@startuml
skinparam shadowing false

start
:Read detection linkage;
switch (Automatic report state?)
case (Resolved)
    :Keep closed decision;
case (Ambiguous)
    :Preserve ambiguous legacy reports;
case (None)
    if (First qualifying score?) then (Yes)
        :Create linked report;
    else (No)
        :Retain detection only;
    endif
case (Open)
    if (Still actionable?) then (Yes)
        :Update open tier;
    else (No)
        :Close with last alerting tier;
    endif
endswitch
:Commit related records;
stop
@enduml
```

## Figure 4.15: AD-10: Classify Risk Severity

```plantuml
@startuml
skinparam shadowing false

start
:Read assessment;
if (Score present?) then (No)
    :Show unscored state;
else (Yes)
    if (At least 80?) then (Yes)
        :Critical;
        :Mark actionable;
    else (No)
        if (At least 60?) then (Yes)
            :High;
            :Mark actionable;
        else (No)
            if (At least 40?) then (Yes)
                :Medium;
                :Mark actionable;
            else (No)
                :Low;
                :Clear current flag;
            endif
        endif
    endif
    :Record detection;
endif
stop
@enduml
```

## Figure 4.16: AD-11: Preserve Assessment Evidence

```plantuml
@startuml
skinparam shadowing false

start
:Read current detection;
if (Valid new assessment?) then (No)
    :Retain prior assessment;
else (Yes)
    :Update current features and reason;
    if (First actionable score?) then (Yes)
        :Capture trigger fields;
    else (No)
        :Keep existing trigger if present;
    endif
    :Attach automatic ID when known;
    :Merge observed status changes;
    :Persist assessment evidence;
endif
stop
@enduml
```

## Figure 4.17: AD-12: Review the Movement Feed

```plantuml
@startuml
skinparam shadowing false

start
:Load 15 recent rows;
switch (Reviewer action?)
case (Pause)
    :Capture visible snapshot;
case (Event)
    :Merge event by movement ID;
    if (Paused?) then (Yes)
        :Count new arrivals only;
    else (No)
        :Refresh displayed row;
    endif
case (Inspect)
    :Fetch selected ID;
    :Show saved evidence;
case (Resume)
    :Refresh first page;
    :Display current list;
endswitch
stop
@enduml
```

## Figure 4.18: AD-13: Monitor Validator Operations

```plantuml
@startuml
skinparam shadowing false

start
:Read public status;
:Identify browser transport;
if (Valid session?) then (No)
    :Show public telemetry;
else (Yes)
    :Load validators and power;
    if (Chain power available?) then (Yes)
        :Use chain values;
    else (No)
        :Compute supported stake shares;
    endif
    :Return power source flag;
    :Preserve unknown uptime;
    :Display validator rows;
endif
stop
@enduml
```

## Figure 4.19: AD-14: Analyze Traffic and Risk

```plantuml
@startuml
skinparam shadowing false

start
:Select analytical view;
switch (Requested measure?)
case (Traffic)
    :Group by day and parent;
    :Count movements and sum native QIE;
    :Apply settled bridge criteria;
case (Risk)
    :Count detections by tier;
    :Exclude unscored rows from scored\nshare;
case (Timing)
    :Collect timed live events;
    :Keep latest 100 valid samples;
case (Routes)
    :Read validator and route data;
endswitch
:Render unit-labeled results;
stop
@enduml
```

## Figure 4.20: AD-15: Investigate Alert History

```plantuml
@startuml
skinparam shadowing false

start
:Read report filters;
if (IDs and page valid?) then (No)
    :Return input error;
    stop
else (Yes)
endif
:Normalize dates to UTC;
:Apply ID and text criteria;
:Order and page results;
if (Query succeeded?) then (No)
    :Report unavailable history;
    stop
else (Yes)
endif
if (Any matches?) then (No)
    :Display empty results;
else (Yes)
    :Compare origin and reasons;
endif
stop
@enduml
```

## Figure 4.21: AD-16: Authenticate a Wallet Session

```plantuml
@startuml
skinparam shadowing false

start
:Request address;
:Issue challenge;
if (Holder approves signature?) then (No)
    :Remain signed out;
    stop
else (Yes)
endif
:Submit address, nonce, and signature;
:Consume stored challenge;
if (Current message and matching signer?) then (No)
    :Reject and require fresh challenge;
else (Yes)
    :Issue 24-hour token;
    :Read session permissions;
    :Join authenticated room;
endif
stop
@enduml
```

## Figure 4.22: AD-17: Record a Manual Alert

```plantuml
@startuml
skinparam shadowing false

start
:Receive authenticated report;
if (Actionable severity and valid\nfields?) then (No)
    :Reject invalid report;
    stop
else (Yes)
endif
:Locate movement by hash;
if (Movement exists?) then (Yes)
    :Use existing ID;
else (No)
    :Create provisional parent;
endif
:Store independent message and tier;
if (Commit succeeds?) then (No)
    :Return failure without publication;
else (Yes)
    :Publish alert and return ID;
endif
stop
@enduml
```

## Figure 4.23: AD-18: Resolve Selected Alerts

```plantuml
@startuml
skinparam shadowing false

start
:Receive closure request;
if (Valid session?) then (No)
    :Return 401;
    stop
else (Yes)
endif
if (Operator permitted?) then (No)
    :Return 403;
    stop
else (Yes)
endif
if (Request kind?) then (Single)
    :Find requested alert;
    if (Found?) then (No)
        :Return 404;
        stop
    else (Yes)
    endif
else (Bulk)
    :Validate ID list;
    if (List valid?) then (No)
        :Return 400;
        stop
    else (Yes)
        :Select matching open rows;
    endif
endif
:Commit resolution times;
:Emit changes and return result;
stop
@enduml
```

## Figure 4.24: AD-19: Assess Submitted Transactions

```plantuml
@startuml
skinparam shadowing false

start
:Receive authenticated submission;
if (Required fields valid?) then (No)
    :Reject invalid data;
    stop
else (Yes)
endif
if (Hash already stored?) then (Yes)
    :Return conflict;
    stop
else (No)
endif
:Score and commit observation;
if (Validation requested?) then (No)
    :Return score and availability;
else (Yes)
    if (Result available?) then (Yes)
        :Return advisory decision;
    else (No)
        :Return 503 with movement ID;
    endif
endif
stop
@enduml
```

## Figure 4.25: AD-20: Distribute Committed Events

```plantuml
@startuml
skinparam shadowing false

start
:Receive event candidate;
if (Status sample?) then (No)
    if (Database commit complete?) then (No)
        :Suppress failed change;
        stop
    else (Yes)
    endif
else (Yes)
endif
:Remove expired connections;
:Emit eligible room event;
if (Alert notification configured?) then (Yes)
    :Dispatch asynchronous request;
    :Record receiver outcome;
else (No)
    :Complete local delivery;
endif
stop
@enduml
```

## Figure 4.26: AD-21: Retrieve Account and Validator Details

```plantuml
@startuml
skinparam shadowing false

start
:Choose lookup;
if (Validator details?) then (Yes)
    :Check session and address;
    if (Authorized and complete?) then (No)
        :Reject request;
    else (Yes)
        :Query validator registry;
        :Return found flag and details;
    endif
else (No)
    :Query account balance;
    if (Provider succeeded?) then (Yes)
        :Return measured balance and unit;
    else (No)
        :Indicate unavailable balance;
    endif
endif
stop
@enduml
```

## Figure 4.27: AD-22: Relay a Signed Transaction

```plantuml
@startuml
skinparam shadowing false

start
:Receive signed EVM request;
if (Session valid?) then (No)
    :Reject unauthenticated call;
    stop
else (Yes)
endif
:Read raw envelope;
if (Prefix and hexadecimal format valid?) then (No)
    :Return format error;
    stop
else (Yes)
endif
:Forward signed bytes;
if (Provider accepted request?) then (No)
    :Return provider failure;
else (Yes)
    :Return submission hash;
    :Await separate chain evidence;
endif
stop
@enduml
```

## Figure 4.28: AD-23: Launch an Isolated Monitoring Session

```plantuml
@startuml
skinparam shadowing false

start
:Parse launcher flags;
if (Demo mode?) then (No)
    :Ignore any simulator request;
    :Enable live worker;
else (Yes)
    if (Distinct database URL?) then (No)
        :Reject shared database URL;
        stop
    else (Yes)
        :Disable worker and checkpoints;
    endif
endif
:Migrate selected database;
if (Migration successful?) then (No)
    :Stop startup;
    stop
else (Yes)
endif
:Start backend and check health;
if (Healthy?) then (No)
    :Stop startup;
else (Yes)
    :Start console;
    :Run simulator only if requested in\ndemo;
endif
stop
@enduml
```

## Figure 4.29: SD-01: Prepare the Node Host

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Operator" as A
participant "Setup manager" as B
participant "Host runtime" as C
participant "Binary source" as D

A -> B : Request setup or preview
B -> C : Identify platform and available runtimes
C --> B : Platform and runtime capabilities
alt Preview requested
    B --> A : Return resolved target
else Native installation
    B -> C : Read cores, memory, and free disk
    C --> B : Resource measurements
    opt All minimum checks pass
        B -> D : Request compatible binary
        D --> B : Return installation artifact
        B -> C : Install and verify executable
    end
    B --> A : Report preparation outcome
end
@enduml
```

## Figure 4.30: SD-02: Configure and Verify a Node

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Operator" as A
participant "Setup manager" as B
participant "Runtime" as C
participant "Node manager" as D
participant "QIE endpoint" as E

A -> B : Apply selected target and options
alt Self-hosted deployment
    B -> C : Prepare target files and genesis as applicable
    opt Startup enabled
        B -> C : Start qied or container
        C --> B : Startup result
        opt Waiting enabled and startup succeeded
            B -> D : Check loopback synchronization
            D -> E : Request local status
            E --> D : Local progress
            D --> B : Verified or incomplete synchronization
        end
    end
else Remote target
    B -> D : Check configured remote URLs
    D -> E : Probe remote endpoint
    E --> D : Remote status
    D --> B : Remote evidence
end
B --> A : Return target-specific report
@enduml
```

## Figure 4.31: SD-03: Report Service and Feed Health

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Browser" as A
participant "Status API" as B
participant "Node manager" as C
participant "Worker" as D
participant "Detector" as E

A -> B : Request node status
alt Cache expired
    B -> C : Probe supported status interfaces
    C --> B : Height and available sync evidence
else Cache valid
    B -> B : Read cached telemetry
end
opt Worker available
    B -> D : Read feed health
    D --> B : Mempool and receipt states
end
B -> E : Check loaded state
E --> B : Detector readiness
B --> A : Return combined public response
@enduml
```

## Figure 4.32: SD-04: Collect Network Observations

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Worker" as A
participant "Pending readers" as B
participant "QIE manager" as C
participant "Chain loop" as D
participant "Checkpoint store" as E

A -> B : Start enabled pending readers
A -> D : Start block processing
par Pending path
    B -> C : Request pending transactions
    C --> B : Objects or unsupported method
    opt No eligible EVM objects
        B -> C : Read pending pool entries
        C --> B : Pending candidates
    end
    B --> A : Emit observations and health
else Block path
    D -> E : Read completed heights
    E --> D : Stored position if available
    D --> C : Fetch numbered blocks and receipts
    C -> D : Execution evidence and snapshot data
    D --> A : Submit observations for processing
    opt Height completed
        D -> E : Save completed height
    end
end
@enduml
```

## Figure 4.33: SD-05: Decode Asset Movements

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Worker" as A
participant "Decoder" as B
participant "Receipt data" as C
participant "Token metadata" as D

A -> B : Decode parent and supplied evidence
alt Supported Cosmos or IBC message
    B -> B : Derive parties, denominations, and message keys
else EVM execution
    B -> C : Inspect outcome and event list
    C --> B : Receipt fields
    opt Successful receipt
        loop Each eligible transfer log
            B -> D : Read decimals and symbol
            D --> B : Available metadata
            B -> B : Retain units or mark quantity unknown
        end
    end
    B -> B : Preserve independent native payment
end
B --> A : Return normalized movements
@enduml
```

## Figure 4.34: SD-06: Reconcile and Persist Movements

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Worker" as A
participant "Database session" as B
participant "Scorer" as C
participant "Asset history" as D
participant "Event service" as E

A -> B : Find movement and lock local processing path
B --> A : Existing identity and status
alt Duplicate or stale observation
    A -> A : Skip unchanged record
else Material evidence
    opt Native payment needs bare key
        A -> B : Reassign token key on existing row
    end
    A -> C : Stage movement and assessment
    C --> B : Write related detection and alert
    A -> B : Commit session
    alt Commit accepted
        B --> A : Durable IDs
        opt Key changed
            A -> D : Rename existing history key
        end
        A -> E : Publish committed movement
    else Commit rejected
        B --> A : Roll back and report failure
    end
end
@enduml
```

## Figure 4.35: SD-07: Extract Asset-Specific Features

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Scorer" as A
participant "Anomaly model" as B
participant "Asset extractor" as C
participant "History" as D

A -> B : Supply hash, time, value, and parties
B -> B : Select extractor by asset key
B -> C : Request prior positive values
C -> D : Exclude matching hash and later times
D --> C : Eligible sample
C --> B : Prior values and count
B -> C : Compare amount and extract inputs
C -> C : Calculate sender cadence and time pairs
C -> D : Upsert the current observation
C --> B : Six values and comparison evidence
B --> A : Return evidence with model result
@enduml
```

## Figure 4.36: SD-08: Score Movements and Recover Missing Results

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Scorer" as A
participant "Anomaly model" as B
participant "Watchlist" as C
participant "Detector" as D
participant "Repository" as E

A -> B : Request movement assessment
B -> C : Match sender and receiver
C --> B : Match evidence if present
B -> D : Predict from six inputs
alt Detector succeeds
    D --> B : Prediction and decision value
    B -> B : Scale risk and apply contextual rules
    B --> A : Score, confidence, version, and timing
    A -> E : Stage assessment
else Detector unavailable
    D --> B : No usable prediction
    B --> A : Report missing inference
    A -> E : Retain existing score or persist null
    opt Later recovery with loaded detector
        A -> E : Select eligible unscored rows
        E --> A : Recovery batch
        A -> B : Score stored movement again
    end
end
@enduml
```

## Figure 4.37: SD-09: Manage Automatic Alerts

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Scorer" as A
participant "Link resolver" as B
participant "Session" as C
participant "Event service" as D

A -> B : Locate owned automatic report
B -> C : Read linked ID or legacy candidates
C --> B : Matching records
B --> A : Ownership and closure state
alt First qualifying result
    A -> C : Insert alert and retain its ID
else Open report remains actionable
    A -> C : Update current tier and message
else Open report falls below threshold
    A -> C : Set closure time and preserve tier
else Closed or ambiguous ownership
    A -> A : Leave existing reports intact
end
C --> A : Return committed outcome through caller
opt Change committed
    A -> D : Announce alert state through caller
end
@enduml
```

## Figure 4.38: SD-10: Classify Risk Severity

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Scorer" as A
participant "Severity policy" as B
participant "Detection" as C
participant "Movement" as D

A -> B : Submit available score
alt Score at least 80
    B --> A : Critical
else Score at least 60
    B --> A : High
else Score at least 40
    B --> A : Medium
else Lower score
    B --> A : Low
end
A -> C : Store current tier and score
A -> B : Check alerting membership
B --> A : Boolean priority flag
A -> D : Update score and flag
@enduml
```

## Figure 4.39: SD-11: Preserve Assessment Evidence

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Scorer" as A
participant "Detection" as B
participant "Alert record" as C
participant "Session" as D

A -> B : Read previous feature document
B --> A : Existing trigger and observed states
A -> B : Replace current assessment fields
opt First qualifying assessment
    A -> C : Obtain automatic alert ID
    C --> A : Stable alert identifier
    A -> B : Save original score, tier, and reason
end
A -> B : Merge applicable status and model evidence
B -> D : Stage feature document
A -> D : Commit through owning caller
D --> A : Confirm stored evidence
@enduml
```

## Figure 4.40: SD-12: Review the Movement Feed

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Reviewer" as A
participant "Console" as B
participant "History API" as C
participant "Event client" as D
participant "Detail drawer" as E

A -> B : Open Transactions
B -> C : Query recent page with limit 15
C --> B : Movement rows and total
A -> B : Pause visible list
D --> B : Deliver new movement or update
B -> B : Merge underlying data and retain snapshot
A -> B : Select visible movement
B -> E : Open by stable ID
E --> C : Request exact transaction ID
C -> E : Saved features and model version
E --> A : Display recorded assessment
A -> B : Resume monitoring
B -> C : Refresh first page
C --> B : Current rows
@enduml
```

## Figure 4.41: SD-13: Monitor Validator Operations

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Operator" as A
participant "Console" as B
participant "Status API" as C
participant "Analytics API" as D
participant "Chain provider" as E

A -> B : Open validator view
par Operational context
    B -> C : Request public telemetry
    C --> B : Node, feed, and detector states
else Validator context
    B -> D : Request validator statistics
    D -> E : Query consensus power
    alt Power returned
        E --> D : Validator power map
    else Power unavailable
        D -> D : Derive supported stake shares
    end
    D --> B : Return rows and power source
end
B -> B : Combine connection and telemetry labels
B --> A : Display validator directory
@enduml
```

## Figure 4.42: SD-14: Analyze Traffic and Risk

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Analyst" as A
participant "Analytics view" as B
participant "Flask API" as C
participant "Database" as D
participant "Timing panel" as E

A -> B : Select Analytics
B -> C : Request seven daily buckets
C -> D : Read movement and detection groups
D --> C : Parent keys, amounts, and tiers
C -> C : Apply attribution and unit rules
C --> B : Distinct counts and volumes
B -> C : Request routes and stored evaluation
C --> B : Route data and saved metrics
opt Valid live inference sample
    B -> E : Append sample to bounded window
    E --> B : Updated latency summary
end
B --> A : Present separate charts and units
@enduml
```

## Figure 4.43: SD-15: Investigate Alert History

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Reviewer" as A
participant "Alert view" as B
participant "Alert API" as C
participant "Database" as D

A -> B : Apply filters or exact ID
B -> C : Send authenticated history query
C -> C : Validate bounds and UTC interval
alt Invalid selection
    C --> B : Return HTTP 400
    B --> A : Explain invalid selection
else Valid selection
    C -> D : Count matches and read ordered page
    D --> C : Reports with movement and detection
    C -> C : Resolve origin and trigger
    C --> B : Return total and matching records
    B --> A : Display report and latest reason
end
@enduml
```

## Figure 4.44: SD-16: Authenticate a Wallet Session

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Console" as A
participant "Wallet" as B
participant "Auth API" as C
participant "Nonce store" as D
participant "Socket service" as E

A -> C : Request challenge for address
C -> D : Issue address-bound nonce
D --> C : Message and expiry
C --> A : Return challenge
A -> B : Sign the exact message
B --> A : EIP-191 signature
A -> C : Submit address, nonce, and signature
C -> D : Consume address and nonce
D --> C : Stored message or missing challenge
alt Current challenge and matching signer
    C --> A : Token and operator flag
    A -> C : Request current session profile
    C --> A : Address and expiration
    A -> E : Connect with token
    E --> A : Join dashboard room
else Invalid or expired proof
    C --> A : Reject and require new challenge
end
@enduml
```

## Figure 4.45: SD-17: Record a Manual Alert

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Reporter" as A
participant "Report API" as B
participant "Database session" as C
participant "Socket service" as D
participant "Webhook" as E

A -> B : Submit hash, severity, and reason
B -> B : Validate request and normalize tier
B -> C : Find parent movement
alt Parent absent
    B -> C : Insert provisional parent and obtain ID
else Parent present
    C --> B : Return ID and available detection
end
B -> C : Insert separate manual report
B -> C : Commit related records
C --> B : Durable report ID
B -> D : Emit manual report
opt Receiver configured
    B -> E : Dispatch asynchronous alert
end
B --> A : Return report ID
@enduml
```

## Figure 4.46: SD-18: Resolve Selected Alerts

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Operator" as A
participant "Alert API" as B
participant "Access policy" as C
participant "Database" as D
participant "Socket service" as E

A -> B : Request individual or bulk closure
B -> C : Verify token and operator status
alt Access denied
    C --> B : No effective permission
    B --> A : Return 401 or 403
else Access permitted
    C --> B : Operator confirmed
    B -> D : Select individual or matching open rows
    D --> B : Selected reports
    opt Records eligible for closure
        B -> D : Commit resolution times
        D --> B : Updated report IDs
        loop Each committed closure
            B -> E : Emit resolved alert ID
        end
    end
    B --> A : Return individual result or batch summary
end
@enduml
```

## Figure 4.47: SD-19: Assess Submitted Transactions

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "API client" as A
participant "Submission API" as B
participant "Scoring service" as C
participant "Session" as D
participant "Event callback" as E

A -> B : Supply hash and route-specific data
B -> D : Check stored identity
alt Existing hash
    B --> A : Return HTTP 409
else New submission
    B -> C : Evaluate and stage movement
    C -> D : Store available assessment and alert
    C --> B : Return score or unavailable result
    B -> D : Commit observation
    D --> B : Return saved IDs
    B -> E : Publish applicable events
    alt Validation without a score
        B --> A : Return HTTP 503 and saved ID
    else Scoring or completed validation
        B --> A : Return HTTP 200 and result
    end
end
@enduml
```

## Figure 4.48: SD-20: Distribute Committed Events

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Commit callback" as A
participant "Socket manager" as B
participant "Session registry" as C
participant "Console" as D
participant "Webhook receiver" as E

A -> B : Supply durable movement or alert
B -> C : Inspect active room members
C --> B : Session expirations
opt Expired sessions exist
    B -> C : Remove expired connections
end
B -> D : Send appropriate event and ID
D -> D : Merge by movement or alert ID
opt Configured alert receiver
    A -> E : Start asynchronous notification
end
opt Reconnection after interruption
    D --> B : Present current token
    B -> D : Restore eligible subscription
    D -> D : Request current history
end
@enduml
```

## Figure 4.49: SD-21: Retrieve Account and Validator Details

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Client" as A
participant "QIE API" as B
participant "Access policy" as C
participant "Node manager" as D
participant "Provider" as E

A -> B : Request balance or validator details
alt Validator resource
    B -> C : Check bearer session
    C --> B : Authorized session or rejection
    opt Authorized address supplied
        B -> D : Query validator address
        D -> E : Read validator record
        E --> D : Registry response
        D --> B : Presence and details
    end
else Public balance resource
    B -> D : Query balance for address
    D -> E : Request account units
    E --> D : Amount or unavailable response
    D --> B : Balance, denomination, and success
end
B --> A : Return resource-specific response
@enduml
```

## Figure 4.50: SD-22: Relay a Signed Transaction

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Client" as A
participant "Broadcast API" as B
participant "Access policy" as C
participant "Node manager" as D
participant "EVM provider" as E

A -> B : Send pre-signed transaction envelope
B -> C : Check session
C --> B : Authorization result
alt Rejected session or invalid envelope
    B --> A : Return access or format error
else Eligible signed envelope
    B -> D : Forward raw transaction
    D -> E : Submit signed bytes
    E --> D : Hash or provider rejection
    D --> B : Return provider outcome
    B --> A : Return submission response
end
@enduml
```

## Figure 4.51: SD-23: Launch an Isolated Monitoring Session

```plantuml
@startuml
skinparam shadowing false

hide footbox
skinparam maxMessageSize 240

participant "Operator" as A
participant "Launcher" as B
participant "Alembic" as C
participant "Flask" as D
participant "Next.js" as E

A -> B : Choose runtime flags
B -> B : Select runtime and verify isolation
alt Identical live and demo database URLs in demo mode
    B --> A : Explain rejected configuration
else Valid configuration
    B -> C : Upgrade selected database
    C --> B : Migration outcome
    opt Migration succeeds
        B -> D : Start API with mode environment
        loop Until ready or startup fails
            B -> D : Request health
            D --> B : Readiness response
        end
        opt Service healthy
            B -> E : Start console with selected mode
            E --> B : Console address
            B --> A : Present application address
        end
    end
end
@enduml
```

## Figure 4.52: CD-01: Prepare the Node Host

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Operator" as A
object "Setup manager" as B
object "Host runtime" as C
object "Binary source" as D

A --> B : 1. select target
B --> C : 2. inspect host
B --> D : 3. obtain native binary
B --> C : 4. verify executable
B --> A : 5. report outcome
@enduml
```

## Figure 4.53: CD-02: Configure and Verify a Node

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Operator" as A
object "Setup manager" as B
object "Runtime" as C
object "Node manager" as D
object "QIE endpoint" as E

A --> B : 1. supply configuration
B --> C : 2. prepare and start
B --> D : 3. choose verification URL
D --> E : 4. request sync evidence
D --> B : 5. return status
B --> A : 6. present report
@enduml
```

## Figure 4.54: CD-03: Report Service and Feed Health

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Browser" as A
object "Status API" as B
object "Node manager" as C
object "Worker" as D
object "Detector" as E

A --> B : 1. request public status
B --> C : 2. refresh stale telemetry
B --> D : 3. read source states
B --> E : 4. read model readiness
B --> A : 5. return available facts
@enduml
```

## Figure 4.55: CD-04: Collect Network Observations

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Worker" as A
object "Pending readers" as B
object "QIE manager" as C
object "Chain loop" as D
object "Checkpoint store" as E

A --> B : 1. start pending readers
B --> C : 2. read pending sources
A --> D : 3. schedule chain pass
D --> E : 4. load progress
D --> C : 5. fetch block evidence
D --> A : 6. deliver observations
D --> E : 7. save completion
@enduml
```

## Figure 4.56: CD-05: Decode Asset Movements

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Worker" as A
object "Decoder" as B
object "Receipt data" as C
object "Token metadata" as D

A --> B : 1. submit parent
B --> C : 2. read outcome and logs
B --> D : 3. resolve contract units
C --> B : 4. supply event indexes
B --> A : 5. return movement set
@enduml
```

## Figure 4.57: CD-06: Reconcile and Persist Movements

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Worker" as A
object "Database session" as B
object "Scorer" as C
object "Asset history" as D
object "Event service" as E

A --> B : 1. match movement
A --> C : 2. request assessment
C --> B : 3. stage dependent rows
A --> B : 4. commit unit of work
A --> D : 5. align renamed key
A --> E : 6. deliver accepted change
@enduml
```

## Figure 4.58: CD-07: Extract Asset-Specific Features

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Scorer" as A
object "Anomaly model" as B
object "Asset extractor" as C
object "History" as D

A --> B : 1. submit context
B --> C : 2. choose asset history
C --> D : 3. read eligible sample
B --> C : 4. compute vector
C --> D : 5. replace current entry
C --> B : 6. return evidence
@enduml
```

## Figure 4.59: CD-08: Score Movements and Recover Missing Results

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Scorer" as A
object "Anomaly model" as B
object "Watchlist" as C
object "Detector" as D
object "Repository" as E

A --> B : 1. request score
B --> C : 2. inspect parties
B --> D : 3. request prediction
D --> B : 4. return model evidence
B --> A : 5. produce bounded result
A --> E : 6. stage or recover row
@enduml
```

## Figure 4.60: CD-09: Manage Automatic Alerts

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Scorer" as A
object "Link resolver" as B
object "Session" as C
object "Event service" as D

A --> B : 1. request ownership
B --> C : 2. read candidates
B --> A : 3. identify eligible report
A --> C : 4. stage alert decision
C --> A : 5. confirm commit through caller
A --> D : 6. publish applicable change
@enduml
```

## Figure 4.61: CD-10: Classify Risk Severity

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Scorer" as A
object "Severity policy" as B
object "Detection" as C
object "Movement" as D

A --> B : 1. classify score
B --> A : 2. return tier
A --> C : 3. record severity
A --> B : 4. check membership
A --> D : 5. store current flag
@enduml
```

## Figure 4.62: CD-11: Preserve Assessment Evidence

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Scorer" as A
object "Detection" as B
object "Alert record" as C
object "Session" as D

A --> B : 1. read earlier evidence
A --> C : 2. obtain linked ID
A --> B : 3. preserve first trigger
B --> D : 4. retain current features
A --> D : 5. finish caller session
@enduml
```

## Figure 4.63: CD-12: Review the Movement Feed

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Reviewer" as A
object "Console" as B
object "History API" as C
object "Event client" as D
object "Detail drawer" as E

A --> B : 1. pause or inspect
B --> C : 2. request recent rows
D --> B : 3. merge live changes
B --> E : 4. supply selected ID
E --> C : 5. fetch exact evidence
E --> A : 6. present stored result
@enduml
```

## Figure 4.64: CD-13: Monitor Validator Operations

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Operator" as A
object "Console" as B
object "Status API" as C
object "Analytics API" as D
object "Chain provider" as E

A --> B : 1. request directory
B --> C : 2. read operational status
B --> D : 3. request validator rows
D --> E : 4. obtain voting power
D --> B : 5. return power source
B --> A : 6. display available statistics
@enduml
```

## Figure 4.65: CD-14: Analyze Traffic and Risk

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Analyst" as A
object "Analytics view" as B
object "Flask API" as C
object "Database" as D
object "Timing panel" as E

A --> B : 1. request measures
B --> C : 2. fetch daily data
C --> D : 3. group stored records
C --> B : 4. return distinct totals
B --> E : 5. summarize timed events
B --> A : 6. label charts
@enduml
```

## Figure 4.66: CD-15: Investigate Alert History

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Reviewer" as A
object "Alert view" as B
object "Alert API" as C
object "Database" as D

A --> B : 1. select criteria
B --> C : 2. submit query
C --> D : 3. count and page
D --> C : 4. supply related evidence
C --> B : 5. return origins and reasons
B --> A : 6. display comparison
@enduml
```

## Figure 4.67: CD-16: Authenticate a Wallet Session

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Console" as A
object "Wallet" as B
object "Auth API" as C
object "Nonce store" as D
object "Socket service" as E

A --> C : 1. request message
C --> D : 2. bind nonce
A --> B : 3. sign challenge
A --> C : 4. submit proof
C --> D : 5. consume nonce
C --> A : 6. issue session
A --> E : 7. join room
@enduml
```

## Figure 4.68: CD-17: Record a Manual Alert

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Reporter" as A
object "Report API" as B
object "Database session" as C
object "Socket service" as D
object "Webhook" as E

A --> B : 1. submit report
B --> C : 2. locate parent
B --> C : 3. insert independent alert
C --> B : 4. return committed ID
B --> D : 5. notify subscribers
B --> E : 6. notify configured receiver
B --> A : 7. acknowledge report
@enduml
```

## Figure 4.69: CD-18: Resolve Selected Alerts

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Operator" as A
object "Alert API" as B
object "Access policy" as C
object "Database" as D
object "Socket service" as E

A --> B : 1. supply selection
B --> C : 2. check authority
B --> D : 3. locate eligible rows
B --> D : 4. commit closures
B --> E : 5. announce each ID
B --> A : 6. return outcome
@enduml
```

## Figure 4.70: CD-19: Assess Submitted Transactions

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "API client" as A
object "Submission API" as B
object "Scoring service" as C
object "Session" as D
object "Event callback" as E

A --> B : 1. send evidence
B --> D : 2. check uniqueness
B --> C : 3. request assessment
C --> D : 4. stage records
B --> D : 5. commit observation
B --> E : 6. publish result
B --> A : 7. return route outcome
@enduml
```

## Figure 4.71: CD-20: Distribute Committed Events

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Commit callback" as A
object "Socket manager" as B
object "Session registry" as C
object "Console" as D
object "Webhook receiver" as E

A --> B : 1. deliver committed data
B --> C : 2. check room eligibility
B --> D : 3. emit event
A --> E : 4. send optional notification
D --> B : 5. renew subscription
@enduml
```

## Figure 4.72: CD-21: Retrieve Account and Validator Details

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Client" as A
object "QIE API" as B
object "Access policy" as C
object "Node manager" as D
object "Provider" as E

A --> B : 1. specify address
B --> C : 2. authorize protected lookup
B --> D : 3. select query
D --> E : 4. request chain data
D --> B : 5. normalize outcome
B --> A : 6. return lookup result
@enduml
```

## Figure 4.73: CD-22: Relay a Signed Transaction

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Client" as A
object "Broadcast API" as B
object "Access policy" as C
object "Node manager" as D
object "EVM provider" as E

A --> B : 1. supply envelope
B --> C : 2. verify access
B --> D : 3. request relay
D --> E : 4. forward payload
D --> B : 5. report node result
B --> A : 6. return status
@enduml
```

## Figure 4.74: CD-23: Launch an Isolated Monitoring Session

```plantuml
@startuml
skinparam shadowing false

hide empty members

object "Operator" as A
object "Launcher" as B
object "Alembic" as C
object "Flask" as D
object "Next.js" as E

A --> B : 1. choose mode
B --> C : 2. upgrade selected schema
B --> D : 3. start service
B --> D : 4. verify health
B --> E : 5. start console
B --> A : 6. report application URL
@enduml
```

## Figure 4.75: Execution and independent review lifecycles

```plantuml
@startuml
skinparam shadowing false

state "Execution" as Exec {
    [*] --> Pending : Await result
    [*] --> Confirmed : First success
    [*] --> Failed : First failure
    Pending --> Confirmed : Success
    Pending --> Failed : Failure
    Confirmed --> Failed : Corrected outcome
}

state "Automatic review" as Review {
    [*] --> NoAlert
    NoAlert --> Open : Score at least 40
    Open --> Closed : Resolved or below 40
    Closed --> Closed : Rescore
}

state "Manual review" as Manual {
    [*] --> Reported : New report
    Reported --> Reviewed : Operator closes
}
@enduml
```

## Figure 4.76: Node preparation and synchronization states

```plantuml
@startuml
skinparam shadowing false

[*] --> Preview : Dry run
Preview --> [*]
[*] --> Preparing : Self-hosted
Preparing --> Ready : Configured
Preparing --> Unsuccessful : Setup error
Ready --> [*] : No start requested
Ready --> Started : Start succeeds
Ready --> Unsuccessful : Start fails
Started --> [*] : No wait
Started --> Checking : Wait
[*] --> Checking : Remote
Checking --> Syncing : Catching up
Checking --> Synced : Verified
Checking --> Unknown : No sync evidence
Syncing --> Checking : Retry
Unknown --> Checking : Retry
Checking --> Incomplete : Wait exhausted
Synced --> [*]
Unsuccessful --> [*]
Incomplete --> [*]
@enduml
```

## Figure 4.77: Runtime components and service interfaces

```plantuml
@startuml
skinparam shadowing false

skinparam componentStyle rectangle

package "Browser components" as Client {
    component "Next.js console" as UI
    component "Transaction drawer" as Detail
    component "Feed and timing panel" as Feed
}
component "Auth routes and nonce\nstore" as Auth
component "Flask resources" as API
component "SQLAlchemy" as ORM
component "Shared scorer" as Score
component "Setup CLI" as CLI
component "QIE node manager" as Node
component "Ingestion worker" as Worker
component "Model and extractor" as Model
database "Fitted forest" as Artifact
database "Application tables" as DB
component "Event callbacks" as Callback
rectangle "Webhook" as Hook
component "Socket manager" as Socket

UI --> Detail
UI --> Feed
UI --> Auth : wallet proof
Detail --> API : movement ID
UI --> API : queries
API --> ORM : database session
API --> Score : submission
CLI --> Node
Node --> Worker : chain data
Worker --> Score
Score --> Model
Model --> Artifact
Score --> ORM
ORM --> DB
Worker --> Callback : after commit
API --> Callback : after commit
Callback --> Hook : alert
Callback --> Socket
Socket --> Feed : eligible events
@enduml
```

## Figure 4.78: Application deployment and external connections

```plantuml
@startuml
skinparam shadowing false

skinparam componentStyle rectangle

node "Operator device" as Device {
    component "Wallet" as Wallet
    component "Browser" as Browser
}
node "Application host" as Service {
    component "Nginx 80 or 443" as Edge
    component "Next.js 3001" as Next
    component "Flask and Socket.IO 5000" as Flask
    component "In-process worker" as Worker
    component "Detector and asset\nhistory" as ML
    database "Checkpoints" as CP
    component "Setup CLI" as CLI
}
database "PostgreSQL or local\nSQLite" as DB
node "Webhook receiver" as Hook
node "QIE host or gateway" as Q
node "Explorer and Cosmos REST" as Extra

Wallet --> Browser : signature
Edge --> Next : console
Edge --> Flask : API and socket
Next --> Flask : rewrites
Flask --> Worker
Worker --> ML
Worker --> CP
Browser --> Edge : proxy
Browser --> Next : direct
Flask --> DB : sessions
Flask --> Hook : alert
CLI --> Q : setup or probe
Worker --> Q : RPC
Worker --> Extra : supplement
@enduml
```

## Figure 5.1: Control flow of the shared severity classifier

```plantuml
@startuml
skinparam shadowing false

usecase "Entry" as A
hexagon "Score at least 80?" as B
rectangle "Return Critical" as C
hexagon "Score at least 60?" as D
rectangle "Return High" as E
hexagon "Score at least 40?" as F
rectangle "Return Medium" as G
rectangle "Return Low" as H
usecase "Exit" as I

A --> B
B --> C : True
B --> D : False
D --> E : True
D --> F : False
F --> G : True
F --> H : False
C --> I
E --> I
G --> I
H --> I
@enduml
```
