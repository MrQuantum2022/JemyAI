```mermaid
graph TD
    A[Liquid Hydrogen LH2 Tank]
    B[Liquid Oxygen LOX Tank]
    C[LH2 Turbopump]
    D[LOX Turbopump]
    E[Gas Generator Pre-burner]
    F[Nozzle Cooling Channels]
    G[Combustion Chamber]
    H[Engine Nozzle]
    I[Thrust]
    %% Phase 1: Propellant Storage and Initial Feed
    A --|Flow: Liquid Hydrogen LH2|--> C
    B --|Flow: Liquid Oxygen LOX|--> D

    %% Phase 2: Gas Generator Operation / Turbine Drive
    A --|Flow: Small amount of LH2|--> E
    B --|Flow: Small amount of LOX|--> E
    E --|Flow: Hot gas|--> C
    E --|Flow: Hot gas|--> D

    %% Phase 3: Pressurization and Regenerative Cooling
    C --|Flow: High-pressure LH2|--> F
    D --|Flow: High-pressure LOX|--> G
    F --|Flow: Warmer, high-pressure LH2|--> G

    %% Phase 4: Combustion and Thrust Generation
    G --|Flow: Hot, high-pressure exhaust gas|--> H
    H --|Output: Thrust|--> I 
   
```