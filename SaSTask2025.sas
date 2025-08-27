/* Step 1: Import Bibb County Firefighter PFAS Data */
proc import datafile="/home/u59960140/SasTask2025/Bibb County Firefighter PFAS Data.xlsx"
    out=pfas_data
    dbms=xlsx
    replace;
    sheet="Sheet1";  /* change if actual sheet name differs */
    getnames=yes;
run;

/* Step 2: Display the full dataset to confirm import */
proc print data=pfas_data;
    title "Bibb County Firefighter PFAS Data";
run;

/* Step 3: Import 2015-2016 NHANES Excel dataset */
proc import datafile="/home/u59960140/SasTask2025/Merged_2015_2016_NHANESData.xls"
    out=nhanes1516
    dbms=xls
    replace;
    getnames=yes;
run;

/* Step 4: Import 2017-2018 NHANES Excel dataset */
proc import datafile="/home/u59960140/SasTask2025/Merged_2017_2018_NHANESDATA.xls"
    out=nhanes1718
    dbms=xls
    replace;
    getnames=yes;
run;

/* Step 5: Add survey_cycle variable to 2015-2016 dataset */
data nhanes1516_labeled;
    set nhanes1516;
    length survey_cycle $9;  
    survey_cycle = "2015_2016";
run;

/* Step 6: Add survey_cycle variable to 2017-2018 dataset */
data nhanes1718_labeled;
    set nhanes1718;   /* <-- now it exists */
    length survey_cycle $9;
    survey_cycle = "2017_2018";
run;

/* Step 7: Quick check: print first 10 rows from each */
proc print data=nhanes1516_labeled (obs=10);
    title "NHANES 2015-2016 with survey_cycle variable";
run;

proc print data=nhanes1718_labeled (obs=10);
    title "NHANES 2017-2018 with survey_cycle variable";
run;

/* Step 8: Combine the labeled NHANES datasets */
data nhanes_all;
    set nhanes1516_labeled
        nhanes1718_labeled;
run;

/* Step 9: Check the combined dataset */
proc contents data=nhanes_all; run;

proc freq data=nhanes_all;
    tables survey_cycle / nocum;
    title "Counts by Survey Cycle in Combined NHANES Dataset";
run;

proc print data=nhanes_all(obs=10);
    title "First 10 Rows of Combined NHANES Dataset";
run;

/* Step 10: Prepare Bibb County dataset with survey_cycle */
data BibbCounty_prep;
    set pfas_data;
    length survey_cycle $11;
    survey_cycle = "BibbCounty";  /* Differentiate from NHANES cycles */
run;

/* Step 11: Standardize gender (sex) variable: 1 = Male, 2 = Female */
data BibbCounty_prep;
    set BibbCounty_prep;
    if sex = "Male" then RIAGENDR = 1;
    else if sex = "Female" then RIAGENDR = 2;
    else RIAGENDR = .;   /* Missing if not reported */
run;

/* Step 12: Standardize race/ethnicity variable into NHANES codes */
/* Adjust mapping depending on your Bibb County race categories */
data BibbCounty_prep;
    set BibbCounty_prep;
    select (race_ethnicity);
        when ("Mexican American")                    RIDRETH1 = 1;
        when ("Other Hispanic")                      RIDRETH1 = 2;
        when ("Non-Hispanic White")                  RIDRETH1 = 3;
        when ("Non-Hispanic Black")                  RIDRETH1 = 4;
        when ("Other Race - Including Multi-Racial") RIDRETH1 = 5;
        otherwise RIDRETH1 = .; /* Missing if not mapped */
    end;
run;

/* Step 13: Check distribution of gender and race/ethnicity */
proc freq data=BibbCounty_prep;
    tables RIAGENDR RIDRETH1 / missing;
    title "Distribution of Gender and Race/Ethnicity in Bibb County Dataset";
run;

/* Step 14: Summarize completeness (n and nmiss) */
proc means data=BibbCounty_prep n nmiss;
    var RIAGENDR RIDRETH1;
    title "Completeness Check for Gender and Race/Ethnicity Variables";
run;

/* Step 15: Create missingness indicators for Chi-Square analysis */
data BibbCounty_prep;
    set BibbCounty_prep;
    gender_miss = (RIAGENDR = .);
    race_miss   = (RIDRETH1 = .);
run;

/* Step 16: Define formats for readability */
proc format;
    value genderf
        1 = "Male"
        2 = "Female"
        . = "Missing";
    value racef
        1 = "Mexican American"
        2 = "Other Hispanic"
        3 = "Non-Hispanic White"
        4 = "Non-Hispanic Black"
        5 = "Other/Multi-Racial"
        . = "Missing";
    value missf
        0 = "Non-Missing"
        1 = "Missing";
run;

/* Step 17: Apply formats */
data BibbCounty_prep;
    set BibbCounty_prep;
    format RIAGENDR genderf. RIDRETH1 racef. gender_miss race_miss missf.;
run;

/* Step 18: Chi-Square Test of Independence - Gender vs Missingness */
proc freq data=BibbCounty_prep;
    tables RIAGENDR*gender_miss / chisq norow nocol nopercent;
    title "Chi-Square Test of Independence: Gender vs Missingness (Bibb County)";
run;

/* Step 19: Chi-Square Test of Independence - Race vs Missingness */
proc freq data=BibbCounty_prep;
    tables RIDRETH1*race_miss / chisq norow nocol nopercent;
    title "Chi-Square Test of Independence: Race/Ethnicity vs Missingness (Bibb County)";
run;

/* Step 20: Check variable types to confirm consistency */
proc contents data=BibbCounty_prep; run;
proc contents data=nhanes_all; run;

/* Step 21: Match firefighters to NHANES participants by gender, race, and close age */
/* First join on gender and race, then allow small age differences */
proc sql;
    create table potential_matches as
    select f.SubjectID as FirefighterID,
           f.RIAGENDR as Firefighter_Gender,
           f.RIDRETH1 as Firefighter_Race,
           f.Age as Firefighter_Age,
           n.SEQN as NHANES_ID,
           n.RIAGENDR as NHANES_Gender,
           n.RIDRETH1 as NHANES_Race,
           n.RIDAGEYR as NHANES_Age,
           abs(f.Age - n.RIDAGEYR) as Age_Diff,
           n.survey_cycle
    from BibbCounty_prep f
    inner join nhanes_all n
        on f.RIAGENDR = n.RIAGENDR
       and f.RIDRETH1 = n.RIDRETH1
    where calculated Age_Diff <= 3   /* allow 3-year tolerance */
    order by FirefighterID, Age_Diff;
quit;

/* Step 22: For each firefighter, pick up to 3 closest matches (3:1 matching) */
proc sort data=potential_matches;
    by FirefighterID Age_Diff;
run;

data matched_3to1;
    set potential_matches;
    by FirefighterID;
    retain match_count;
    if first.FirefighterID then match_count=0;
    match_count+1;
    if match_count <= 3;  /* keep only first 3 matches */
    drop match_count;
run;

/* Step 23: Check matching results */
proc freq data=matched_3to1;
    tables Firefighter_Gender*NHANES_Gender
           Firefighter_Race*NHANES_Race / norow nocol nopercent;
    title "Matched Firefighters vs NHANES Participants: Gender & Race Balance";
run;

proc means data=matched_3to1 mean std min max;
    var Firefighter_Age NHANES_Age Age_Diff;
    title "Age Comparison Between Firefighters and Matched NHANES Participants";
run;

/* Step 24: Save matched dataset for later analysis */
proc export data=matched_3to1
    outfile="/home/u59960140/SasTask2025/Matched_Firefighter_NHANES_3to1.xlsx"
    dbms=xlsx
    replace;
run;

/* Step 25: Prepare dataset for ANOVA/Tukey HSD */
/* Create a combined dataset with Bibb County firefighters and their matched NHANES participants */
data age_analysis;
    set BibbCounty_prep(in=a)
        matched_3to1(in=b);
    length group $15;
    if a then do;
        group = "BibbCounty";
        Age   = Age;   /* Firefighter age variable */
    end;
    else if b then do;
        group = survey_cycle;   /* NHANES cycle: 2015_2016 or 2017_2018 */
        Age   = NHANES_Age;     /* NHANES age variable */
    end;
run;

/* Step 26: Run ANOVA with Tukey’s HSD test */
proc anova data=age_analysis;
    class group;
    model Age = group;
    means group / tukey cldiff;
    title "ANOVA with Tukey HSD Test for Age Differences";
run;
quit;

/* Step 27: Check summary stats for context */
proc means data=age_analysis mean std min max n;
    class group;
    var Age;
    title "Descriptive Statistics for Age by Group";
run;

/* ===========================================================
   STEP 28: Merge PFAS variables into matched dataset
   =========================================================== */
proc sql;
    create table matched_3to1_pfas as
    select a.*, b.*
    from matched_3to1 a
    left join nhanes_all b
    on a.NHANES_ID = b.SEQN;
quit;

/* ===========================================================
   STEP 29: Paired T-Test for PFAS Analytes via Macro
   =========================================================== */
%macro paired_ttest(pfas_vars=);
    %let i=1;
    %let var=%scan(&pfas_vars,&i);
    %do %while(&var ne);
        proc ttest data=matched_3to1_pfas;
            class survey_cycle; /* Bibb vs NHANES */
            var &var;
            title "Paired T-Test for &var: Bibb vs NHANES (Matched 3:1)";
        run;
        %let i=%eval(&i+1);
        %let var=%scan(&pfas_vars,&i);
    %end;
%mend;

/* Call macro with PFAS analytes — adjust variable names to your dataset */
%paired_ttest(
    pfas_vars=LBXPFDE LBXPFDO LBXPFHS LBXPFNA LBXPFUA LBXBFOA LBXMFOS LBXMPAH LBXNFOA LBXNFOS
);

/* ===========================================================
   STEP 30: Generalized Linear Model (GLM)
   =========================================================== */
proc glm data=matched_3to1_pfas;
    class RIAGENDR RIDRETH1 survey_cycle;
    model LBXPFDE = Age RIAGENDR RIDRETH1 survey_cycle years_worked / solution;
    title "GLM Regression for PFDE with Demographics & Firefighter Site";
run;
quit;

/* ===========================================================
   STEP 31: Backward & Forward Regression (force Age + Sex)
   =========================================================== */
proc reg data=matched_3to1_pfas;
    model LBXPFDE = Age RIAGENDR RIDRETH1 years_worked / selection=backward include=2;
    title "Backward Regression for PFDE (forcing Age & Sex)";
run;

proc reg data=matched_3to1_pfas;
    model LBXPFDE = Age RIAGENDR RIDRETH1 years_worked / selection=forward include=2;
    title "Forward Regression for PFDE (forcing Age & Sex)";
run;

/* ===========================================================
   STEP 32: Correlation Analysis
   =========================================================== */
proc corr data=matched_3to1_pfas pearson spearman kendall;
    var Age years_worked LBXPFDE LBXPFHS LBXPFNA;
    with RIAGENDR RIDRETH1;
    title "Correlation of Age, Sex, Race, Site with PFAS Analytes";
run;

/* ===========================================================
   STEP 33: Macro for PFAS Regression/Correlation
   =========================================================== */
%macro analyze_pfas(var=);
    /* Basic Regression */
    proc reg data=matched_3to1_pfas;
        model &var = Age RIAGENDR RIDRETH1 years_worked;
        title "Regression of &var with Demographics & Years Worked";
    run; quit;

    /* Nested model without Race */
    proc reg data=matched_3to1_pfas;
        model &var = Age RIAGENDR years_worked;
        title "Nested Model (No Race) for &var";
    run; quit;

    /* Nested model without Sex */
    proc reg data=matched_3to1_pfas;
        model &var = Age RIDRETH1 years_worked;
        title "Nested Model (No Sex) for &var";
    run; quit;

    /* Interaction: Age × Sex */
    proc reg data=matched_3to1_pfas;
        model &var = Age|RIAGENDR;
        title "Interaction Model Age × Sex for &var";
    run; quit;

    /* Stepwise Selection */
    proc reg data=matched_3to1_pfas;
        model &var = Age RIAGENDR RIDRETH1 years_worked / selection=stepwise include=2;
        title "Stepwise Regression for &var (forcing Age & Sex)";
    run; quit;
%mend;
