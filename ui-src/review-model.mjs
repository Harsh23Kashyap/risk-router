export const methods=['native','warnings_only','schema_only','bound_only','features_only','snapshot_only','bound_features','bound_snapshot','features_snapshot','contract','strict_manifest'];
export const dispositions=['request missing input evidence','reconcile operator snapshot','request independent calibration evidence','defer'];
export function queue(index,method,filter,query=''){
 if(!methods.includes(method)||!['changes','abstain','all'].includes(filter))throw Error('Invalid queue');
 const slot=methods.indexOf(method);return index.filter(row=>(filter==='all'||filter==='changes'&&row.routes[slot]!==row.routes[0]||filter==='abstain'&&row.routes[slot]==='abstain')&&(`${row.id} ${row.description}`).toLowerCase().includes(query.toLowerCase()));
}
export function reasons(tier){return ['schema','bound','features','snapshot'].filter(k=>!tier[k]);}
export function packet(meta,record,method,disposition,notes=''){
 if(!methods.includes(method)||!dispositions.includes(disposition)||!record||!meta.index.some(r=>r.id===record.id))throw Error('Invalid review');
 return {schema:'routing-escalation-review-v2',scope:'Saved authored deployment-contract conformance; not answer correctness or a risk guarantee',case_id:record.id,cohort:record.cohort,description:record.description,selected_method:method,selected_result:record.results[method],native_result:record.results.native,combined_result:record.results.contract,strongest_manifest_result:record.results.strict_manifest,tiers:Object.fromEntries(['cheap','expensive'].map(k=>[k,{failed_contract_checks:reasons(record.tiers[k]),...record.tiers[k]}])),reviewer_disposition:disposition,notes,freeze_sha256:meta.freeze_sha256,protocol_sha256:meta.protocol_sha256,case_chunk_sha256:meta.chunks[String(meta.index.find(r=>r.id===record.id).chunk)],limits:['All inputs and scripted responses are authored; no LLM or retrieval call','A matching local declaration is not external authentication','Declared bound and support signal do not establish answer truth']};
}
