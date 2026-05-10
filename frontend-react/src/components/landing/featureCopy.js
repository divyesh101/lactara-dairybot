/**
 * Per-module editorial copy used by the "Learn more" modal on Section 3
 * of the landing page. Each module has THREE long paragraph fields
 * — `what`, `why`, `does` — plus `who` (a single line) and `examples`
 * (sample queries). Bullet-list `helps` was removed per spec request:
 * the modal now reads as flowing prose, not a checklist.
 *
 * Keys mirror the module ids (A..I).
 */

export const FEATURE_COPY = {
  A: {
    what:
      'This is the day-to-day care of the milking herd — the housing the cows sleep in, the comfort of their bedding, the hygiene of their feed alleys, the genetic decisions that shape next year\'s heifers, the calf-rearing routine that keeps the next generation alive, and the small early-warning signs (a stiff gait, a dropped ear, a missed meal) that quietly precede a serious clinical problem. It is the upstream stage that decides whether everything downstream — milk yield, fertility, lifetime productivity — even has a chance.',
    why:
      'Animal welfare is not a soft word in dairy: it is the hardest economic lever you have. A cow living in a wet, crowded, poorly ventilated shed will simply not give the milk her genetics promise. Lameness alone costs an Indian dairy farm an estimated ₹3,000–₹6,000 per cow per lactation in lost yield, treatment, and culling — and almost all of it is preventable. Catching mastitis, milk fever, or a calving complication in the first 24 hours is also exponentially cheaper than treating it after a vet has been called.',
    does:
      'Talk to DairyBot about housing layouts, breed selection for your climate and herd size, calving and colostrum protocols, biosecurity SOPs for visitors and vehicles, calf-shed design, and the red-flag symptoms that should send you running for a vet. The bot will explain each recommendation in plain language, point at the regulation or research it comes from, and refuse to play doctor — anything clinical comes back with a "please consult a registered veterinarian" banner you can\'t turn off.',
    who:
      'Smallholder and commercial dairy farmers, farm managers, vet students, and extension officers.',
    examples: [
      'How big should each stall be for a Holstein cow?',
      'Calf has loose stools and is weak — what should I do?',
      'Best breed for a smallholder in Maharashtra?',
    ],
  },
  B: {
    what:
      'Feed and fodder strategy is the discipline of getting the right nutrients into the cow at the right cost. It covers ration balancing across crude protein, total digestible nutrients, metabolisable energy and minerals; dry-matter-intake targeting; silage and hay management; mineral and vitamin supplementation; and the seasonal recalibration of the entire ration as green-fodder availability swings between the kharif and rabi cycles. Every gram of milk a cow produces traces back to a gram of feed she digested.',
    why:
      'Feed is the single largest line item on every dairy P&L — typically 60–70 % of operating cost — and simultaneously the single biggest lever on yield, milk fat, fertility, and herd longevity. A poorly balanced ration shows up as low yield, low solids, repeat breeders, and chronic acidosis well before it shows up on a feed bill. Conversely, a small upgrade — switching one cake, adding a mineral mix, fixing the chop length on silage — often pays for itself inside a month.',
    does:
      'DairyBot computes simplified NRC-2001 ration targets for your specific cows (body-weight, milk yield, lactation stage), advises on fodder quality and ensiling, troubleshoots low-yield cases, and benchmarks what you are feeding against what is locally available. It can also run a built-in feed-ration calculator to give you a starting recipe you can hand to your farm worker, and it will cite ICAR / NDDB feeding standards behind every number it gives you.',
    who:
      'Dairy nutritionists, farm managers, feed-mill operators, and extension agents.',
    examples: [
      'Build me a TMR for 400 kg crossbred cow giving 12 L/day',
      'My cow eats less in summer — why and what do I do?',
      'How long does maize silage need to ferment?',
    ],
  },
  C: {
    what:
      'Clean-milk production at the parlour. This is the routine that begins minutes before milking — pre-strip, pre-dip, dry, attach, post-dip — and includes parlour sanitation, milking-machine maintenance, somatic-cell-count monitoring, mastitis prevention, and the painstaking discipline of always milking the most-infected cow last. It is the boring, repetitive, daily work that decides whether your bulk tank passes a Grade-A standard or gets rejected at the dock.',
    why:
      'Hygiene at the udder is the difference between premium-grade milk and a tank-load that nobody will buy. A 1 lakh cell/mL rise in somatic cell count translates to a measurable drop in yield AND a payment-grade penalty at most cooperatives — long before the cow looks clinically sick. Subclinical mastitis silently costs Indian dairies more than every other disease combined. And the entire problem is preventable with a 5-minute routine done correctly twice a day.',
    does:
      'DairyBot walks you through the clean-milk SOP step by step in your language, interprets your bulk tank or individual-cow SCC results, recommends teat-dip products and contact times grounded in research, and tells you exactly when a cow needs the California Mastitis Test or a vet referral. Built-in calculators map an SCC reading to a mastitis severity band so you can act on a number, not a hunch.',
    who:
      'Milking parlour operators, herd managers, quality officers in cooperatives.',
    examples: [
      'How do I do a California Mastitis Test?',
      'Cow gives clumpy milk in one quarter — what now?',
      'Recommended teat-dip and contact time?',
    ],
  },
  D: {
    what:
      'The cold chain is everything that happens to milk between the udder and the processing plant. It starts with the farm-gate Bulk Milk Cooler that has to drop a 37 °C body-warm liquid down to 4 °C within an hour, runs through insulated tankers and aggregation hubs, and ends at the dairy plant\'s receiving bay. Every link is an opportunity for the temperature to creep up and the bacteria to take over.',
    why:
      'Every additional hour above 4 °C roughly doubles the bacterial load in raw milk. A single warm tanker, a power cut at a BMC, or a slow first leg from a remote village can turn a saleable batch into spoilage by the time it reaches the plant — and the spoilage usually shows up not at the dock but as a shortened shelf life two weeks later in a customer\'s fridge. Cold-chain failure is the single biggest invisible source of microbial spoilage in Indian dairy.',
    does:
      'DairyBot models the temperature × time risk for any leg of your route, sizes a BMC against your daily collection volume, troubleshoots tanker delays, and maps your operation against FSSAI and BIS cold-chain clauses. The cold-chain calculator can tell you in seconds whether a 9 °C tanker arrival after a 3-hour delay should be accepted, downgraded, or rejected.',
    who:
      'Cooperative procurement officers, BMC operators, dairy logistics planners.',
    examples: [
      'BMC sized for 2,000 L per day — what tonnage compressor?',
      'Milk reached plant at 9 °C — is it still grade A?',
      'Why does FSSAI require 4 °C and not 6 °C?',
    ],
  },
  E: {
    what:
      'Dairy plant unit operations: pasteurisation in its three flavours (LTLT, HTST, UHT), homogenisation, centrifugal separation, evaporation, spray drying, fermentation, and the Clean-In-Place cycles that scrub everything between batches. This is the engineering layer of dairy — where physics, microbiology, and economics meet on a stainless-steel floor.',
    why:
      'Process design directly dictates microbial safety, shelf life, sensory quality, and energy cost. Get the pasteurisation D and Z values right and you have a 5-log kill of pathogens with milk that still tastes like milk; get them wrong and you have a recall, a lawsuit, or a reputational crisis. CIP cycle parameters are the same — the difference between a 1 % and a 0.1 % residue isn\'t cosmetic, it\'s often regulatory.',
    does:
      'DairyBot solves D-value and Z-value math, designs full 5-step CIP cycles scaled to your soil load and pipe diameter, compares process trade-offs (HTST vs UHT, single-stage vs two-stage homogenisation, drum vs spray drying), and references plant-engineering standards. Two built-in calculators — pasteurisation equivalence and CIP cycle design — turn questions you would otherwise ask a senior engineer into 30-second answers.',
    who:
      'Plant engineers, food technologists, processing-plant trainees.',
    examples: [
      'HTST equivalent of LTLT 63 °C × 30 min?',
      'Design a 5-step CIP for a 50 mm yoghurt line',
      'Why is UHT shelf-stable but HTST is not?',
    ],
  },
  F: {
    what:
      'Quality testing and food-safety compliance: adulteration screening, microbial testing, FSSAI / BIS / Codex regulatory work, HACCP planning, traceability, and the audit trails that prove every other stage actually did its job. This is the function that signs off on whether a product can leave the plant and whether the operation can keep its licence.',
    why:
      'Failing a regulatory test costs more than a year\'s QC budget — between recalls, fines, brand damage, and lost trade. Indian standards are not static either: FSSAI gazette notifications and BIS amendments mean a six-month-old SOP is often already stale. The quality function is the cheapest insurance policy a dairy buys, and the most expensive thing to get wrong.',
    does:
      'DairyBot helps you select the right confirmatory test for a given symptom, walks you through MBRT, lactometer, DMAB, and other procedures step by step, builds you the skeleton of a HACCP plan for any product line, and cites the controlling FSSAI or BIS clause for every specification it gives. The adulteration-test selector calculator turns a one-line problem ("sample failed acidity") into a ranked diagnostic plan in seconds.',
    who:
      'Food-safety officers, QC lab technicians, regulatory-affairs leads.',
    examples: [
      'MBRT shows decolourisation in 90 minutes — what grade?',
      'Which FSSAI standard covers adulteration of milk?',
      'Build me a HACCP plan for a yoghurt line',
    ],
  },
  G: {
    what:
      'Packaging selection, distribution-cold-chain planning, retail shelf-life management, and the hard trade-offs between aseptic, flexible, and rigid pack formats. This is the customer-facing edge of dairy — the part the consumer actually picks up off a shelf and is the only physical contact point between your product and your buyer.',
    why:
      'A perfectly safe, expertly processed product with the wrong label, the wrong barrier film, or a misjudged shelf-life statement still gets pulled — and the recall costs more than the entire packaging line. Packaging is also where consumer marketing meets food regulation: you cannot promise organic, A2, or "fresh" on a label without the back-end traceability to defend it.',
    does:
      'DairyBot compares pack formats by cost-per-unit, oxygen and moisture barrier, shelf life, and Indian retail conditions. It walks through every mandatory FSSAI labelling field, flags retail cold-chain failure modes that quietly shorten shelf life, and helps you build the case for an aseptic upgrade or a cold-chain audit when the spoilage data demands it.',
    who:
      'Packaging engineers, brand and product managers, distribution leads.',
    examples: [
      'Aseptic vs HDPE for 1 L pasteurised milk — what wins?',
      'Mandatory FSSAI labelling fields for paneer?',
      'Why does shrink-wrap make milk spoil faster on retail shelves?',
    ],
  },
  H: {
    what:
      'By-products, footprint, and the circularity of a dairy operation. This stage covers manure management, biogas, whey utilisation, water and energy efficiency, effluent treatment, and the carbon and water accounting that increasingly comes attached to procurement contracts. It is dairy\'s answer to the climate and circular-economy questions that are no longer optional.',
    why:
      'Sustainability is rapidly stopping being a branding exercise and starting to be a procurement requirement. Large buyers, export markets, and Indian regulators (CPCB effluent standards in particular) all increasingly demand evidence of low-emission, water-efficient, waste-recovering dairy operations. And every "waste" stream — whey, manure, water — is a revenue line in disguise once you know how to handle it.',
    does:
      'DairyBot recommends whey-recovery routes ranked by capex and ROI for your scale, sizes biogas digesters against herd size and retention time, walks you through CPCB-compliant ETP design stage by stage, and benchmarks your footprint metrics against industry baselines. It will cite real CPCB notifications and FAO sustainability frameworks rather than vague claims.',
    who:
      'Sustainability officers, plant operations, environmental consultants.',
    examples: [
      'Best whey-recovery route for a small paneer plant?',
      'Size a biogas digester for 30 dairy cows',
      'CPCB effluent standards for a dairy plant?',
    ],
  },
  I: {
    what:
      'Reproductive management — the stage that determines whether a cow earns her keep next year. It covers heat detection, artificial-insemination protocols and timing, gestation tracking, calving care, and the fertility records that turn a herd from a guessing game into a managed system. Done well, it is invisible. Done poorly, it is the silent reason a profitable farm slowly becomes a marginal one.',
    why:
      'Calving interval is the financial heartbeat of a dairy herd: a 30-day slip in conception costs roughly the same as one cow\'s entire monthly milk yield. Indian smallholder farms commonly run on 15–18 month intervals when 12–13 is achievable, and the difference compounds across a herd of 20 cows into a six-figure annual loss. Almost all of it is recoverable with sharper heat detection and AI-timing discipline.',
    does:
      'DairyBot walks through visual and behavioural heat-detection protocols, gives you the optimal AI window for a cow that came into heat last evening, explains gestation-stage milestones, flags dystocia red flags that should never be managed without a vet, and helps you build a fertility-record routine that is realistic for your scale. Hands-on intervention is always punted to a registered vet — by design.',
    who:
      'Herd managers, AI technicians, dairy science students.',
    examples: [
      'When should I inseminate a cow that came in heat last evening?',
      'Cow has been bred 3 times without success — what next?',
      'Signs of dystocia I should never ignore',
    ],
  },
};

export function getFeatureCopy(id) {
  return FEATURE_COPY[id] || null;
}
