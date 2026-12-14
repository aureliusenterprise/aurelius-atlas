/**
 * The catalogue label for every attribute the shipped metamodel can render in
 * the editor (EDT-33). Each string rides the Aurelius dictionary key
 * `search.components.editor.attribute.<name>` in both locales, so a field
 * label is a translated string wherever the metamodel only carries the raw
 * attribute name (7-33, DD-722). The map is the editor's whole label set —
 * `labelOf` still prefers it over `displayName`/name (EDT-03) and the
 * relationship pickers share it (EDT-34). `$localize` is global — the
 * `@angular/localize` types and polyfill carry it (SHL-08's idiom).
 */

/**
 * The localized label of every catalogue-known attribute, by attribute name.
 * @returns the label map the editor passes into the field builders
 */
export function attributeLabels(): Record<string, string> {
    return {
        ProcessOwner: $localize`:@@search.components.editor.attribute.ProcessOwner:Process Owners`,
        abbreviation: $localize`:@@search.components.editor.attribute.abbreviation:Abbreviation`,
        active: $localize`:@@search.components.editor.attribute.active:Active`,
        anchor: $localize`:@@search.components.editor.attribute.anchor:Anchor`,
        antonyms: $localize`:@@search.components.editor.attribute.antonyms:Antonyms`,
        assignedEntities: $localize`:@@search.components.editor.attribute.assignedEntities:Assigned Entities`,
        attributeType: $localize`:@@search.components.editor.attribute.attributeType:Attribute Type`,
        attributes: $localize`:@@search.components.editor.attribute.attributes:Data Attributes`,
        branch: $localize`:@@search.components.editor.attribute.branch:Branch`,
        businessOwner: $localize`:@@search.components.editor.attribute.businessOwner:Data Owners`,
        businessOwnerAttribute: $localize`:@@search.components.editor.attribute.businessOwnerAttribute:Business Owner Attributes`,
        businessOwnerEntity: $localize`:@@search.components.editor.attribute.businessOwnerEntity:Business Owner Entities`,
        businessRuleDescription: $localize`:@@search.components.editor.attribute.businessRuleDescription:Business Rule Description`,
        categories: $localize`:@@search.components.editor.attribute.categories:Categories`,
        changeLog: $localize`:@@search.components.editor.attribute.changeLog:Change Log`,
        checkKind: $localize`:@@search.components.editor.attribute.checkKind:Check Kind`,
        childDataset: $localize`:@@search.components.editor.attribute.childDataset:Child Datasets`,
        childEntity: $localize`:@@search.components.editor.attribute.childEntity:Child Entities`,
        childField: $localize`:@@search.components.editor.attribute.childField:Child Fields`,
        childSystem: $localize`:@@search.components.editor.attribute.childSystem:Subsystems`,
        childrenCategories: $localize`:@@search.components.editor.attribute.childrenCategories:Child Categories`,
        classifies: $localize`:@@search.components.editor.attribute.classifies:Classifies`,
        clientId: $localize`:@@search.components.editor.attribute.clientId:Client ID`,
        collectionTime: $localize`:@@search.components.editor.attribute.collectionTime:Collection time`,
        collections: $localize`:@@search.components.editor.attribute.collections:Collection`,
        compliantMessage: $localize`:@@search.components.editor.attribute.compliantMessage:Compliant Message`,
        dataDomain: $localize`:@@search.components.editor.attribute.dataDomain:Data Domain`,
        dataEntity: $localize`:@@search.components.editor.attribute.dataEntity:Data Entity`,
        dataQuality: $localize`:@@search.components.editor.attribute.dataQuality:Data Quality`,
        datasetGuid: $localize`:@@search.components.editor.attribute.datasetGuid:Dataset GUID`,
        datasets: $localize`:@@search.components.editor.attribute.datasets:Dataset`,
        description: $localize`:@@search.components.editor.attribute.description:Description`,
        dimension: $localize`:@@search.components.editor.attribute.dimension:Dimension`,
        displayName: $localize`:@@search.components.editor.attribute.displayName:Display Name`,
        domainLead: $localize`:@@search.components.editor.attribute.domainLead:Domain Leads`,
        email: $localize`:@@search.components.editor.attribute.email:Email`,
        endTime: $localize`:@@search.components.editor.attribute.endTime:End time`,
        errorMessage: $localize`:@@search.components.editor.attribute.errorMessage:Error Message`,
        execTime: $localize`:@@search.components.editor.attribute.execTime:Execution Time`,
        expression: $localize`:@@search.components.editor.attribute.expression:Expression`,
        expressionVersion: $localize`:@@search.components.editor.attribute.expressionVersion:Expression Version`,
        fieldType: $localize`:@@search.components.editor.attribute.fieldType:Field Type`,
        fields: $localize`:@@search.components.editor.attribute.fields:Data Fields`,
        filterRequired: $localize`:@@search.components.editor.attribute.filterRequired:Filter Required`,
        fullName: $localize`:@@search.components.editor.attribute.fullName:Full Name`,
        hashCode: $localize`:@@search.components.editor.attribute.hashCode:Hash Code`,
        id: $localize`:@@search.components.editor.attribute.id:ID`,
        inputToProcesses: $localize`:@@search.components.editor.attribute.inputToProcesses:Input to Processes`,
        inputs: $localize`:@@search.components.editor.attribute.inputs:Inputs`,
        isA: $localize`:@@search.components.editor.attribute.isA:Is A`,
        language: $localize`:@@search.components.editor.attribute.language:Language`,
        longDescription: $localize`:@@search.components.editor.attribute.longDescription:Long Description`,
        meanings: $localize`:@@search.components.editor.attribute.meanings:Meanings`,
        metrics: $localize`:@@search.components.editor.attribute.metrics:Metrics`,
        metricsId: $localize`:@@search.components.editor.attribute.metricsId:Metrics ID`,
        name: $localize`:@@search.components.editor.attribute.name:Name*`,
        nonCompliantMessage: $localize`:@@search.components.editor.attribute.nonCompliantMessage:Non-compliant Message`,
        operation: $localize`:@@search.components.editor.attribute.operation:Operation`,
        operationEndTime: $localize`:@@search.components.editor.attribute.operationEndTime:Operation end time`,
        operationParams: $localize`:@@search.components.editor.attribute.operationParams:Operation Parameters`,
        operationStartTime: $localize`:@@search.components.editor.attribute.operationStartTime:Operation start time`,
        optionalField: $localize`:@@search.components.editor.attribute.optionalField:Optional Field`,
        outputFromProcesses: $localize`:@@search.components.editor.attribute.outputFromProcesses:Output from Processes`,
        outputs: $localize`:@@search.components.editor.attribute.outputs:Outputs`,
        owner: $localize`:@@search.components.editor.attribute.owner:Owner`,
        ownerName: $localize`:@@search.components.editor.attribute.ownerName:Owner Name`,
        params: $localize`:@@search.components.editor.attribute.params:Parameters`,
        parentCategory: $localize`:@@search.components.editor.attribute.parentCategory:Parent Category`,
        parentDataset: $localize`:@@search.components.editor.attribute.parentDataset:Parent Dataset`,
        parentEntity: $localize`:@@search.components.editor.attribute.parentEntity:Parent Entity`,
        parentField: $localize`:@@search.components.editor.attribute.parentField:Parent Field`,
        parentSystem: $localize`:@@search.components.editor.attribute.parentSystem:Parent System`,
        passed: $localize`:@@search.components.editor.attribute.passed:Passed`,
        preferredTerms: $localize`:@@search.components.editor.attribute.preferredTerms:Preferred Terms`,
        preferredToTerms: $localize`:@@search.components.editor.attribute.preferredToTerms:Preferred to Terms`,
        processOwner: $localize`:@@search.components.editor.attribute.processOwner:Process Owners`,
        processes: $localize`:@@search.components.editor.attribute.processes:Processes`,
        qualityDimension: $localize`:@@search.components.editor.attribute.qualityDimension:Quality Dimension`,
        qualifiedName: $localize`:@@search.components.editor.attribute.qualifiedName:Qualified Name`,
        queryText: $localize`:@@search.components.editor.attribute.queryText:Query Text`,
        replacedBy: $localize`:@@search.components.editor.attribute.replacedBy:Replaced By`,
        replacementTerms: $localize`:@@search.components.editor.attribute.replacementTerms:Replacement Terms`,
        replicatedFrom: $localize`:@@search.components.editor.attribute.replicatedFrom:Replicated from`,
        replicatedTo: $localize`:@@search.components.editor.attribute.replicatedTo:Replicated to`,
        result: $localize`:@@search.components.editor.attribute.result:Result`,
        resultCount: $localize`:@@search.components.editor.attribute.resultCount:Result Count`,
        resultSummary: $localize`:@@search.components.editor.attribute.resultSummary:Result Summary`,
        rowsChecked: $localize`:@@search.components.editor.attribute.rowsChecked:Rows Checked`,
        rowsFailed: $localize`:@@search.components.editor.attribute.rowsFailed:Rows Failed`,
        ruleDescription: $localize`:@@search.components.editor.attribute.ruleDescription:Rule Description`,
        ruleGuid: $localize`:@@search.components.editor.attribute.ruleGuid:Rule GUID`,
        ruleType: $localize`:@@search.components.editor.attribute.ruleType:Rule Type`,
        runAtMs: $localize`:@@search.components.editor.attribute.runAtMs:Run At`,
        runId: $localize`:@@search.components.editor.attribute.runId:Run ID`,
        savedSearches: $localize`:@@search.components.editor.attribute.savedSearches:Saved Searches`,
        score: $localize`:@@search.components.editor.attribute.score:Score`,
        scoreKey: $localize`:@@search.components.editor.attribute.scoreKey:Score Key`,
        searchParameters: $localize`:@@search.components.editor.attribute.searchParameters:Search Parameters`,
        searchType: $localize`:@@search.components.editor.attribute.searchType:Search Type`,
        seeAlso: $localize`:@@search.components.editor.attribute.seeAlso:See Also`,
        serviceType: $localize`:@@search.components.editor.attribute.serviceType:Service Type`,
        shortDescription: $localize`:@@search.components.editor.attribute.shortDescription:Short Description`,
        source: $localize`:@@search.components.editor.attribute.source:Sources`,
        sourceServerName: $localize`:@@search.components.editor.attribute.sourceServerName:Source Server Name`,
        startTime: $localize`:@@search.components.editor.attribute.startTime:Start time`,
        steward: $localize`:@@search.components.editor.attribute.steward:Business Data Stewards`,
        stewardAttribute: $localize`:@@search.components.editor.attribute.stewardAttribute:Steward Attributes`,
        stewardEntity: $localize`:@@search.components.editor.attribute.stewardEntity:Steward Entities`,
        synonyms: $localize`:@@search.components.editor.attribute.synonyms:Synonyms`,
        system: $localize`:@@search.components.editor.attribute.system:System`,
        systems: $localize`:@@search.components.editor.attribute.systems:Systems`,
        targetServerName: $localize`:@@search.components.editor.attribute.targetServerName:Target Server Name`,
        terms: $localize`:@@search.components.editor.attribute.terms:Terms`,
        timeToLiveMillis: $localize`:@@search.components.editor.attribute.timeToLiveMillis:Time To Live (ms)`,
        translatedTerms: $localize`:@@search.components.editor.attribute.translatedTerms:Translated Terms`,
        translationTerms: $localize`:@@search.components.editor.attribute.translationTerms:Translation Terms`,
        typeAlias: $localize`:@@search.components.editor.attribute.typeAlias:Type alias`,
        uiParameters: $localize`:@@search.components.editor.attribute.uiParameters:UI Parameters`,
        uniqueName: $localize`:@@search.components.editor.attribute.uniqueName:Unique Name`,
        usage: $localize`:@@search.components.editor.attribute.usage:Usage`,
        usedBy: $localize`:@@search.components.editor.attribute.usedBy:Used By`,
        userDescription: $localize`:@@search.components.editor.attribute.userDescription:User Description`,
        userName: $localize`:@@search.components.editor.attribute.userName:User Name`,
        userProfile: $localize`:@@search.components.editor.attribute.userProfile:User Profile`,
        uses: $localize`:@@search.components.editor.attribute.uses:Uses`,
        validValues: $localize`:@@search.components.editor.attribute.validValues:Valid Values`,
        validValuesFor: $localize`:@@search.components.editor.attribute.validValuesFor:Valid Values For`,
        verdict: $localize`:@@search.components.editor.attribute.verdict:Verdict`,
    };
}

/**
 * The plural label for the few relationship names whose picker reads singular
 * on one form and plural on another (EDT-34 as amended, DD-1026). A
 * relationship attribute's cardinality decides which form the picker shows: a
 * `SINGLE` end reads {@link attributeLabels}, a `SET`/`LIST` end reads this
 * map first and falls back to it. Only the three names the shipped metamodel
 * carries with both cardinalities — `dataEntity`, `collections`, `datasets` —
 * need an entry; every other picker is one cardinality everywhere and states
 * it in {@link attributeLabels} alone. Each string rides the dictionary key
 * `search.components.editor.attributePlural.<name>` in both locales.
 * @returns the plural label map the relationship picker builder reads
 */
export function attributeLabelsPlural(): Record<string, string> {
    return {
        collections: $localize`:@@search.components.editor.attributePlural.collections:Collections`,
        dataEntity: $localize`:@@search.components.editor.attributePlural.dataEntity:Data Entities`,
        datasets: $localize`:@@search.components.editor.attributePlural.datasets:Datasets`,
    };
}
