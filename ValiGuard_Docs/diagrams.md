## Figure 3.1: System-wide use cases for the six proposal requirements

```plantuml
@startuml
skinparam shadowing false

left to right direction
skinparam nodesep 18
skinparam ranksep 32

actor "Validator operator" as O
actor "QIE mainnet" as Q
actor "Security analyst" as A
rectangle "ValiGuard AI" as SYS {
    usecase "UC-01\nAutomated Node\nOrchestration Module" as U1
    usecase "UC-02\nReal-Time Data Ingestion\nPipeline" as U2
    usecase "UC-03\nAI-Powered Anomaly\nScoring Engine" as U3
    usecase "UC-04\nReal-Time Alerting\nMechanism" as U4
    usecase "UC-05\nUnified Dashboard\nVisualization" as U5
    usecase "UC-06\nHistorical Analysis and\nAuditing" as U6
}

O <--> U1 : Setup and status
Q --> U1 : Chain data
Q --> U2 : Pending and confirmed
Q --> U3 : Ingested activity
U3 --> A : Scores
U4 --> A : Alerts
U5 <--> A : Live views
U6 <--> A : Queries and reasons
@enduml
```

## Figure 3.2: UC-01: Automated Node Orchestration Module

```plantuml
@startuml
skinparam shadowing false
' FR-01: Automated Node Orchestration Module
caption FR-01

left to right direction

actor "Validator operator" as O
actor "QIE mainnet" as Q
rectangle "ValiGuard AI" as SYS {
    usecase "UC-01\nAutomated Node\nOrchestration Module" as U1
}

O --> U1 : Starts deployment
Q --> U1 : Supplies chain data
U1 --> O : Synchronization result
@enduml
```

## Figure 3.3: UC-02: Real-Time Data Ingestion Pipeline

```plantuml
@startuml
skinparam shadowing false
' FR-02: Real-Time Data Ingestion Pipeline
caption FR-02

left to right direction

actor "QIE mainnet" as Q
rectangle "ValiGuard AI" as SYS {
    usecase "UC-02\nReal-Time Data Ingestion\nPipeline" as U2
}

Q --> U2 : Pending transactions
Q --> U2 : Confirmed transactions
@enduml
```

## Figure 3.4: UC-03: AI-Powered Anomaly Scoring Engine

```plantuml
@startuml
skinparam shadowing false
' FR-03: AI-Powered Anomaly Scoring Engine
caption FR-03

left to right direction

actor "QIE mainnet" as Q
actor "Security analyst" as A
rectangle "ValiGuard AI" as SYS {
    usecase "UC-03\nAI-Powered Anomaly\nScoring Engine" as U3
}

Q --> U3 : Transactions via ingestion
U3 --> A : Risk scores via dashboard
@enduml
```

## Figure 3.5: UC-04: Real-Time Alerting Mechanism

```plantuml
@startuml
skinparam shadowing false
' FR-04: Real-Time Alerting Mechanism
caption FR-04

left to right direction

actor "Security analyst" as A
rectangle "ValiGuard AI" as SYS {
    usecase "UC-04\nReal-Time Alerting\nMechanism" as U4
}

U4 --> A : Immediate severity\nnotification
@enduml
```

## Figure 3.6: UC-05: Unified Dashboard Visualization

```plantuml
@startuml
skinparam shadowing false
' FR-05: Unified Dashboard Visualization
caption FR-05

left to right direction

actor "Security analyst" as A
rectangle "ValiGuard AI" as SYS {
    usecase "UC-05\nUnified Dashboard\nVisualization" as U5
}

A --> U5 : Opens dashboard
U5 --> A : Live feed and traffic\ncharts
@enduml
```

## Figure 3.7: UC-06: Historical Analysis and Auditing

```plantuml
@startuml
skinparam shadowing false
' FR-06: Historical Analysis and Auditing
caption FR-06

left to right direction

actor "Security analyst" as A
rectangle "ValiGuard AI" as SYS {
    usecase "UC-06\nHistorical Analysis and\nAuditing" as U6
}

A --> U6 : Queries past alerts
U6 --> A : Flagged events and reasons
@enduml
```

## Figure 4.1: Layered architecture of ValiGuard AI

```plantuml
@startuml
skinparam packageStyle frame
skinparam packageFontSize 12
skinparam ranksep 55
skinparam nodesep 46
skinparam shadowing false

skinparam componentStyle rectangle

package "QIE data sources" as Ext {
    rectangle "Tendermint, EVM, explorer\nand Cosmos REST" as Net
}
package "Ingestion and orchestration" as Ops {
    component "Python deployment scripts" as Setup
    component "Node manager" as Node
    component "Pending readers and chain\nloop" as Worker
}
package "Application and API" as Core {
    component "Shared scoring service" as Score
    component "Event callbacks" as Events
    component "Flask query resources" as API
    component "Alert severity policy" as Policy
}
package "Machine learning" as ML {
    component "Anomaly model" as Model
    component "Isolation Forest" as Detect
    component "Asset history and\nwatchlist" as Features
}
package "Persistence" as Data {
    database "SQLAlchemy with\nPostgreSQL or SQLite" as Store
}
package "Presentation" as View {
    component "Live feed, bridge charts\nand alert history" as Web
}
rectangle "Optional webhook" as Hook

Setup --> Node : configure and\nsynchronize
Node --> Worker : observations
Score --> Policy : threshold\ndecision
Model --> Detect
Model --> Features
Net --> Node : chain evidence
Worker --> Score : movements
Score --> Model : feature\ncontext
Score --> Store : atomic\nwrite
Store --> API : history
API --> Web : query\nresults
Policy --> Store : qualifying\nalert
Worker --> Events : commit\ncallback
Events --> Web : updates
Events ..> Hook : alert\ncallback

Policy -[hidden]down-> API
Score -[hidden]down-> Events
Store -[hidden]down-> Web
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

## Figure 4.3: Level 0 data flow diagram of ValiGuard AI

```plantuml
@startuml
skinparam shadowing false

left to right direction

rectangle "Validator operator" as O
usecase "0. ValiGuard AI" as V
rectangle "QIE mainnet" as Q
rectangle "Security analyst" as A

O --> V : Host and network settings
V --> O : Deployment and sync status
V --> Q : Peer and RPC requests
Q --> V : Chain data and pending and\nconfirmed transactions
A --> V : Dashboard and history\nqueries
V --> A : Live risk feed and bridge\ncharts
V --> A : Immediate alert and\nseverity
V --> A : Past alerts and\nexplanations
@enduml
```

## Figure 4.4: Level 1 data flows for the six proposal functions

```plantuml
@startuml
skinparam shadowing false

rectangle "Validator operator" as O
usecase "1. Deploy and synchronize\nnode" as P1
rectangle "QIE mainnet" as Q
usecase "2. Ingest mainnet\ntransactions" as P2
database "D1. Transactions" as D1
usecase "3. Score historical\ndeviation" as P3
database "D2. Assessments" as D2
usecase "4. Classify and notify" as P4
database "D3. Alert history" as D3
rectangle "Security analyst" as A
usecase "5. Visualize activity" as P5
usecase "6. Retrieve and explain\nflags" as P6

O --> P1 : Host and network settings
P1 --> O : Deployment and sync status
P1 --> Q : Peer requests
Q --> P1 : Chain data
P1 --> P2 : Node endpoint
P2 --> Q : RPC requests
Q --> P2 : Mempool and confirmed\ntransactions
P2 --> D1 : Observed movements
P2 --> P3 : Current observation
D1 --> P3 : Earlier observations
P3 --> D2 : Score and context
P3 --> P4 : Risk score
P4 --> D3 : Flag and trigger
P4 --> A : Immediate alert and\nseverity
D1 --> P5 : Transactions and bridge\nactivity
D2 --> P5 : Risk levels
A --> P5 : Dashboard query
P5 --> A : Live risk feed and bridge\ncharts
A --> P6 : History query
D3 --> P6 : Matching events
D2 --> P6 : Decision evidence
D1 --> P6 : Transaction context
P6 --> A : Past alerts and\nexplanations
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
class Validator
class Transaction
class AnomalyDetection
class Alert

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

## Figure 4.6: AD-01: Automated Node Orchestration Module

```plantuml
@startuml
skinparam shadowing false
' FR-01: Automated Node Orchestration Module
caption FR-01 | AD-01: Automated Node Orchestration Module

start
:Invoke Python scripts;
:Resolve host and QIE settings;
if (Host checks pass?) then (No)
    :Deployment incomplete;
    stop
else (Yes)
    :Install or locate qied;
    :Initialize node home, genesis and peers;
endif
if (Configuration and startup succeed?) then (No)
    :Deployment incomplete;
    stop
else (Yes)
    :Begin synchronization with QIE peers;
endif
repeat :Read local height and sync indicator;
    if (Synchronization verified?) then (Yes)
        :Node deployed and synchronized;
        stop
    else (No)
    endif
    backward :Wait for the next check;
repeat while (Checks remaining?) is (Yes) not (No)
:Synchronization unverified;
stop
@enduml
```

## Figure 4.7: AD-02: Real-Time Data Ingestion Pipeline

```plantuml
@startuml
skinparam shadowing false
' FR-02: Real-Time Data Ingestion Pipeline
caption FR-02 | AD-02: Real-Time Data Ingestion Pipeline

start
:Connect to QIE mainnet;
:Run continuous independent readers;
fork
    repeat :Read the mempool;
    repeat while (Pending entry available?) is (No) not (Yes)
    :Decode pending transaction;
fork again
    repeat :Request blocks and receipts through RPC;
    repeat while (New block data available?) is (No) not (Yes)
    :Decode included transactions and outcomes;
end merge
:Match each parent and movement;
if (Matching observation exists?) then (Yes)
    :Reconcile stronger evidence;
else (No)
    :Record first observation;
endif
:Supply transaction for assessment;
:End one observation cycle;
stop
@enduml
```

## Figure 4.8: AD-03: AI-Powered Anomaly Scoring Engine

```plantuml
@startuml
skinparam shadowing false
' FR-03: AI-Powered Anomaly Scoring Engine
caption FR-03 | AD-03: AI-Powered Anomaly Scoring Engine

skinparam ranksep 25

(*) --> "Receive an ingested transaction" as A
--> "Identify the movement and its asset" as B
--> "Select historical observations" as C
--> "Compute statistical and temporal features" as D
if "Model result available?" then
    -->[No] "Retain the unscored observation" as F
    --> "Retry after recovery" as G
    --> C
else
    -->[Yes] "Apply the score transformation" as H
    --> "Constrain the result to 0 through 100" as I
    --> "Retain score and historical context" as J
    if "More movements in this transaction?" then
        -->[Yes] B
    else
        -->[No] "All movements assessed" as L
        --> (*)
    endif
endif
@enduml
```

## Figure 4.9: AD-04: Real-Time Alerting Mechanism

```plantuml
@startuml
skinparam shadowing false
' FR-04: Real-Time Alerting Mechanism
caption FR-04 | AD-04: Real-Time Alerting Mechanism

start
:Monitor transaction scores;
if (Valid score available?) then (No)
    :Await assessment;
    stop
else (Yes)
endif
if (Score at least 80?) then (Yes)
    :Label Critical;
else (No)
    if (Score at least 60?) then (Yes)
        :Label High;
    else (No)
        if (Score at least 40?) then (Yes)
            :Label Medium;
        else (No)
            :No qualifying breach;
            stop
        endif
    endif
endif
:Associate alert with transaction and reason;
if (Commit succeeds?) then (Yes)
    :Immediately emit labeled notification;
    :Continue monitoring;
else (No)
    :No committed alert;
endif
stop
@enduml
```

## Figure 4.10: AD-05: Unified Dashboard Visualization

```plantuml
@startuml
skinparam shadowing false
' FR-05: Unified Dashboard Visualization
caption FR-05 | AD-05: Unified Dashboard Visualization

skinparam ranksep 40

(*) --> "Open the dashboard" as A
--> "Load recent transactions and traffic data" as B
--> "Render the transaction feed" as C
if "Risk score available?" then
    -->[Yes] "Apply risk color and label to each scored entry" as E
    --> "Draw charts of overall bridge traffic" as G
else
    -->[No] "Identify entries awaiting assessment" as F
    --> G
endif
G --> if "Session active?" then
    -->[Yes] "Receive updates or refresh the data" as J
    --> "Merge entries and refresh traffic totals" as K
    --> C
else
    -->[No] "End session" as I
    --> (*)
endif
@enduml
```

## Figure 4.11: AD-06: Historical Analysis and Auditing

```plantuml
@startuml
skinparam shadowing false
' FR-06: Historical Analysis and Auditing
caption FR-06 | AD-06: Historical Analysis and Auditing

start
:Transaction flagged;
:Associate event with its original explanation;
:Retain the flagged event in the database;
:Receive a historical query;
:Search matching alerts;
if (Query succeeds?) then (No)
    :Retrieval unavailable;
    stop
else (Yes)
endif
if (Matching events?) then (No)
    :Display an empty result;
    stop
else (Yes)
    :Select an alert and its transaction;
endif
if (Original reason available?) then (Yes)
    :Display transaction and original reasoning;
    :Review historical evidence;
else (No)
    :Identify incomplete evidence;
endif
stop
@enduml
```

## Figure 4.12: SD-01: Automated Node Orchestration Module

```plantuml
@startuml
skinparam shadowing false
' FR-01: Automated Node Orchestration Module
caption FR-01 | SD-01: Automated Node Orchestration Module

hide footbox
skinparam maxMessageSize 240

actor "Operator" as O
participant "Python setup" as S
participant "Host" as H
participant "QIE node" as N
participant "QIE peers" as Q

O -> S : Run full deployment
S -> H : Check resources and client
H --> S : Host readiness
alt Host is ready
    S -> H : Install and configure qied
    H -> N : Start the configured node
    N -> Q : Request chain data
    Q --> N : Supply blocks
    loop Until synchronized or checks exhausted
        S -> N : Read local height and sync flag
        N --> S : Report current state
    end
    S --> O : Return synchronization outcome
else Host cannot proceed
    S --> O : Identify failed prerequisite
end
@enduml
```

## Figure 4.13: SD-02: Real-Time Data Ingestion Pipeline

```plantuml
@startuml
skinparam shadowing false
' FR-02: Real-Time Data Ingestion Pipeline
caption FR-02 | SD-02: Real-Time Data Ingestion Pipeline

hide footbox
skinparam maxMessageSize 240

participant "QIE mempool" as M
participant "QIE RPC" as R
participant "Ingestion worker" as W
participant "Movement store" as D
participant "Scorer" as S

par Pending loop
    W -> M : Read pending transactions
    M --> W : Pending observations
else Chain loop
    W -> R : Read blocks and execution results
    R --> W : Transactions and receipts
end
loop For each available observation
    W -> W : Decode and identify movements
    W -> D : Look up parent and movement keys
    D --> W : Prior evidence if present
    W -> W : Reconcile execution and amount
    W -> S : Supply current observation
    S --> W : Staged assessment or unscored record
    W -> D : Commit associated changes
    D --> W : Accepted identity
end
@enduml
```

## Figure 4.14: SD-03: AI-Powered Anomaly Scoring Engine

```plantuml
@startuml
skinparam shadowing false
' FR-03: AI-Powered Anomaly Scoring Engine
caption FR-03 | SD-03: AI-Powered Anomaly Scoring Engine

hide footbox
skinparam maxMessageSize 240

participant "Worker" as W
participant "Scorer" as S
participant "Asset history" as H
participant "ML detector" as M
participant "Data store" as D

loop For every ingested transaction and movement
    W -> S : Supply current transaction evidence
    S -> H : Select prior comparable activity
    H --> S : Reference and deviation features
    S -> M : Evaluate the feature vector
    alt Inference succeeds
        M --> S : Return decision value
        S -> S : Compute risk within 0 to 100
        S -> D : Stage score and evidence
        S --> W : Return assessment
    else Inference unavailable
        M --> S : No usable result
        S -> D : Stage observation without a score
        S --> W : Identify outstanding assessment
    end
end
@enduml
```

## Figure 4.15: SD-04: Real-Time Alerting Mechanism

```plantuml
@startuml
skinparam shadowing false
' FR-04: Real-Time Alerting Mechanism
caption FR-04 | SD-04: Real-Time Alerting Mechanism

hide footbox
skinparam maxMessageSize 240

participant "Scorer" as S
participant "Worker" as W
participant "Severity policy" as P
participant "Database" as D
participant "Event service" as E
actor "Analyst" as A

W -> S : Process observation
S -> P : Evaluate a valid score
P --> S : Return classification
alt Medium or High or Critical
    S -> D : Stage alert and original reason
    D --> S : Return alert identity
    S --> W : Return staged result
    W -> D : Commit changes
    alt Commit succeeds
        D --> W : Confirm write
        W -> E : Dispatch alert immediately
        E --> A : Send immediate labeled alert
    else Write fails
        D --> W : Report rollback
    end
else Below the threshold
    S -> D : Stage assessment alone
    S --> W : Return nonqualifying result
    W -> D : Commit assessment
end
@enduml
```

## Figure 4.16: SD-05: Unified Dashboard Visualization

```plantuml
@startuml
skinparam shadowing false
' FR-05: Unified Dashboard Visualization
caption FR-05 | SD-05: Unified Dashboard Visualization

hide footbox
skinparam maxMessageSize 240

actor "Analyst" as A
participant "Dashboard" as B
participant "Query API" as R
participant "Event service" as E

A -> B : Open live dashboard
B -> E : Subscribe to live updates
B -> R : Request recent transactions
R --> B : Return entries and risk levels
B -> R : Request bridge traffic totals
R --> B : Return chart series
B --> A : Display color-coded feed and charts
loop While monitoring
    E --> B : Supply transaction or risk update
    B -> B : Match entry and apply risk color
    B -> R : Refresh traffic data
    R --> B : Return updated series
    B --> A : Refresh feed and charts
end
@enduml
```

## Figure 4.17: SD-06: Historical Analysis and Auditing

```plantuml
@startuml
skinparam shadowing false
' FR-06: Historical Analysis and Auditing
caption FR-06 | SD-06: Historical Analysis and Auditing

hide footbox
skinparam maxMessageSize 240

actor "Auditor" as A
participant "History view" as B
participant "Alert API" as R
participant "Database" as D

A -> B : Enter alert search criteria
B -> R : Submit query
R -> D : Select matching retained alerts
D --> R : Return matches and total
alt One or more matches
    R -> D : Obtain movements and trigger context
    D --> R : Return original and current evidence
    R --> B : Provide events with explanations
    A -> B : Select a flagged transaction
    B --> A : Present reason and historical comparison
else No matching alerts
    R --> B : Return empty page
    B --> A : Show no matching events
end
@enduml
```

## Figure 4.18: CD-01: Automated Node Orchestration Module

```plantuml
@startuml
skinparam shadowing false
' FR-01: Automated Node Orchestration Module
caption FR-01 | CD-01: Automated Node Orchestration Module

hide empty members
skinparam ranksep 48
skinparam nodesep 34

object "Validator operator" as O
object "Setup manager" as S
object "Host runtime" as H
object "QIE validator node" as N
object "QIE peers" as Q
object "Node manager" as M

O --> S : 1. Run deployment\nscripts
S --> H : 2. Check and\nprepare host
H --> N : 3. Start configured\ndaemon
N --> Q : 4. Exchange chain\ndata
S --> M : 5. Request\nverification
M --> N : 6. Read\nsynchronization\nstate
N --> M : 7. Report progress
M --> S : 8. Return result
S --> O : 9. Report\ndeployment outcome
@enduml
```

## Figure 4.19: CD-02: Real-Time Data Ingestion Pipeline

```plantuml
@startuml
skinparam shadowing false
' FR-02: Real-Time Data Ingestion Pipeline
caption FR-02 | CD-02: Real-Time Data Ingestion Pipeline

hide empty members
skinparam ranksep 48
skinparam nodesep 34

object "QIE mempool" as M
object "Pending reader" as P
object "Ingestion worker" as W
object "QIE RPC" as R
object "Block reader" as B
object "Decoder" as D
object "Movement store" as T
object "Scoring service" as S

M --> P : 1. Return pending\ndata
P --> W : 2. Supply pending\nevidence
R --> B : 3. Return block and\nreceipt
B --> W : 4. Supply confirmed\nevidence
W --> D : 5. Decode\ntransaction
D --> W : 6. Return movement\nkeys
W --> T : 7. Match earlier\nobservations
W --> S : 8. Supply\nreconciled evidence
@enduml
```

## Figure 4.20: CD-03: AI-Powered Anomaly Scoring Engine

```plantuml
@startuml
skinparam shadowing false
' FR-03: AI-Powered Anomaly Scoring Engine
caption FR-03 | CD-03: AI-Powered Anomaly Scoring Engine

hide empty members
skinparam ranksep 48
skinparam nodesep 34

object "Ingestion worker" as W
object "Scoring service" as S
object "Feature extractor" as F
object "Asset history" as H
object "ML detector" as M
object "Assessment store" as D
object "Alert policy" as P

W --> S : 1. Submit transaction
S --> F : 2. Request\ncomparison
F --> H : 3. Select\nearlier activity
H --> F : 4. Return\nreference sample
F --> S : 5. Return\ndeviation features
S --> M : 6. Evaluate\nfeatures
M --> S : 7. Return\ndecision
S --> D : 8. Stage bounded\nscore and reason
S --> P : 9. Supply\nscore

F -[hidden]down-> D
M -[hidden]down-> P
@enduml
```

## Figure 4.21: CD-04: Real-Time Alerting Mechanism

```plantuml
@startuml
skinparam shadowing false
' FR-04: Real-Time Alerting Mechanism
caption FR-04 | CD-04: Real-Time Alerting Mechanism

hide empty members
skinparam ranksep 48
skinparam nodesep 34

object "Scoring service" as S
object "Severity policy" as P
object "Alert store" as D
object "Ingestion worker" as W
object "Event service" as E
object "Security analyst" as A

S --> P : 1. Supply risk\nscore
P --> S : 2. Return\napplicable tier
S --> D : 3. Stage qualifying\nevent
S --> W : 4. Return pending\nchanges
W --> D : 5. Commit\ntransaction
D --> W : 6. Confirm write
W --> E : 7. Dispatch labeled\nalert
E --> A : 8. Notify\nimmediately
@enduml
```

## Figure 4.22: CD-05: Unified Dashboard Visualization

```plantuml
@startuml
skinparam shadowing false
' FR-05: Unified Dashboard Visualization
caption FR-05 | CD-05: Unified Dashboard Visualization

hide empty members
skinparam ranksep 48
skinparam nodesep 34

object "Security analyst" as A
object "Dashboard" as B
object "Query API" as R
object "Transaction feed" as F
object "Chart component" as C
object "Event service" as E

A --> B : 1. Open session
B --> R : 2. Request recent\nentries
R --> F : 3. Return risk\nlevels
F --> B : 4. Supply\ncolor-coded rows
B --> R : 5. Request overall\ntraffic
R --> C : 6. Supply time\nseries
C --> B : 7. Draw traffic\ncharts
E --> B : 8. Deliver new\nobservations
B --> A : 9. Refresh\npresentation
@enduml
```

## Figure 4.23: CD-06: Historical Analysis and Auditing

```plantuml
@startuml
skinparam shadowing false
' FR-06: Historical Analysis and Auditing
caption FR-06 | CD-06: Historical Analysis and Auditing

hide empty members
skinparam ranksep 48
skinparam nodesep 34

object "Auditor" as A
object "History view" as V
object "Alert API" as R
object "Alert records" as D
object "Movements and detections" as T

A --> V : 1. Specify search\ncriteria
V --> R : 2. Query past\nalerts
R --> D : 3. Find matching\nflags
D --> R : 4. Return alert and\nmovement IDs
R --> T : 5. Request original\nevidence
T --> R : 6. Return reason\nand context
R --> V : 7. Supply explained\nresults
V --> A : 8. Display selected\nflag and reason
@enduml
```

## Figure 4.24: Execution evidence and automatic alert states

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

state "Threshold assessment" as Review {
    [*] --> Unscored
    Unscored --> BelowThreshold : Score below 40
    Unscored --> Flagged : Score at least 40
    BelowThreshold --> Flagged : First qualifying assessment
    Flagged --> Flagged : Update qualifying tier
    Flagged --> Archived : Score falls below 40
    Archived --> Archived : Retain original reason
}
@enduml
```

## Figure 4.25: Node preparation and synchronization states

```plantuml
@startuml
skinparam shadowing false

[*] --> Preparing : Run deployment scripts
Preparing --> Ready : Configured
Preparing --> Unsuccessful : Setup error
Ready --> Started : Start succeeds
Ready --> Unsuccessful : Start fails
Started --> Checking : Start synchronization checks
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

## Figure 4.26: Runtime components and service interfaces

```plantuml
@startuml
skinparam packageStyle rectangle
skinparam ranksep 55
skinparam nodesep 46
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
component "Bridge charts" as Charts
component "Setup CLI" as CLI
component "QIE node manager" as Node
component "Ingestion worker" as Worker
component "Model and extractor" as Model
component "Severity policy" as Threshold
database "Fitted forest" as Artifact
database "Application tables" as DB
component "Event callbacks" as Callback
rectangle "Webhook" as Hook
component "Socket manager" as Socket
component "Score" as Score

UI --> Detail
UI --> Feed
UI --> Auth : wallet\nproof
Detail --> API : movement\nID
UI --> API : queries
API --> ORM : database\nsession
API --> Charts : traffic\naggregates
CLI --> Node
Node --> Worker : chain data
Worker --> Score
Score --> Model
Score --> Threshold
Threshold --> ORM : alert\ndecision
Model --> Artifact
Score --> ORM
ORM --> DB
Worker --> Callback : after commit
Charts --> UI
Callback --> Hook : alert
Callback --> Socket
Socket --> Feed : eligible\nevents

Detail -[hidden]down-> Auth
Auth -[hidden]down-> API
@enduml
```

## Figure 4.27: Application deployment and external connections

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
