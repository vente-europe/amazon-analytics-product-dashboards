import re
# key: (kind, label, regex)  kind: neg / pos / both
T_TREAT={
 'not_work':('neg',r"nichts gebracht|immer ?noch|resistent|verschwendung|non è efficace|purtroppo non|no vale para nada|como agua|no hace nada|poco eficiente|estamos igual|todo igual|no ha surgido efecto|no acaba|wirkt (überhaupt |leider |gar )?nicht|hilft (überhaupt |leider |gar )?nicht|nicht geholfen|keine(rlei)? wirkung|wirkungslos|unwirksam|nutzlos|bringt (gar )?nichts|leben (noch|weiter)|lebend|überlebt|krabbel|non funziona|non ha funzionato|inutile|non serve|non è servito|ancora (vivi|pidocchi)|pidocchi vivi|nessun (effetto|risultato)|non ha (fatto )?effetto|non (li )?uccide|no funciona|no (me |nos )?(ha )?funcionado|no funcionó|no sirv|no ha servido|siguen vivos|salen vivos|vivos|no mata|no hace (nada|efecto)|ineficaz|no es (tan |muy |nada )?eficaz|no (los )?quita|no da resultado|sin efecto|doesn.?t work|does not work|did not work|didn.?t help"),
 'nits':('neg',r"nisse|lendin|uova|liendr|huevo|nits"),
 'greasy':('neg',r"\bfett\b|ölhaube|petroleum|abspülen|appiccic|pegajos|rutsch|resbal|slippery|fettig|ölig|schmier|auswasch|rauswasch|ausspül|\bunt[aoie]|oleos|grass[oa]|risciacqu|difficile da (lavare|togliere)|grasient|aceitos|graso|grasa|aclar|difícil de (quitar|retirar)|lavados|resina"),
 'comb':('both',r"kamm|pettin|peine|liendrer|lendrer|peineta"),
 'smell_bad':('neg',r"stinkt|gestank|eklig|riecht (sehr |ziemlich )?(stark|unangenehm|eklig|nach erbroch)|geruch (etwas |sehr )?(unangenehm|stark|intensiv)|puzza|odore (forte|sgradevole|cattivo|terribile)|olor (muy |super |tan )?(fuerte|desagradable|penetrante|insoportable|asfixiante)|huele (muy |super |fatal|mal|fuerte)|alcohol|aguarrás|insecticida"),
 'irritation':('neg',r"brenn|reiz|ausschlag|atemnot|übelkeit|juck|bruci|irrit|pizzic|arross|\bocchi\b|picor|escoz|quema|irrit|\bojos\b|tóxic|toxic|asfixi|respirar|intoxic|atópica|alergi"),
 'hair_damage':('neg',r"trocken|haarausfall|spröde|unkämmbar|crespi|secchi|rovina|seccat|reseca|estropea|daña el pelo|pelo (seco|áspero)|haare (sind|wurden) .*(kaputt|trocken)"),
 'damaged':('neg',r"chafad|destrozad|vac[ií]o|sin tap[oó]n|gorro|versiegelt|defekt|leaking|verpackung|kaputt|ausgelaufen|beschädigt|geöffnet|fehlt|fehlte|undicht|aperto|rott[oa]|perdeva|schiacciat|scadut|scadenza|mancava|manca|senza pettine|abiert[oa]|rot[oa]\b|dañad|caducad|falta|faltaba|derramad|(?:venía|llegó|parece|ya|vino) usad|liendrera usada|peine .{0,20}usad|incomplet|precint|deteriorad"),
 'price':('neg',r"teuer|zu wenig|reicht nicht|\bcar[oa]\b|costoso|piccol|prezzo alto|pequeñ|60 ?ml|no (te )?da|dos botes|no llega|un único uso|precio"),
 'works':('pos',r"wirkt|hilft|geholfen|zuverlässig|effektiv|wirksam|\bweg\b|befreit|funktioniert|funziona|efficace|risolto|eliminat|spariti|uccide|funciona|eficaz|efectivo|mata|elimina|se acab|adi[oó]s|solucion|works"),
 'one_app':('pos',r"eine anwendung|einmal(ige|ig)?\b|einmalige|erste(n|m)? (mal|behandlung|anwendung)|una (sola )?applicazione|un.?applicazione|prima applicazione|una (sola )?volta|una passata|una (sola )?aplicaci|primera aplicaci|a la primera|un solo uso|una vez"),
 'fast':('pos',r"schnell|minuten|kurze|sofort|minut|rapid|velo|rápid|en poco tiempo|al momento"),
 'easy':('pos',r"einfach|leicht anzu|unkompliziert|facil|semplic|pratic|fácil|sencill|práctic|cómod"),
 'gentle':('pos',r"verträglich|sanft|schonend|ohne chemie|ohne insektizid|delicat|natural|senza insetticid|suave|sin insecticida|no estropea|no daña"),
 'smell_ok':('pos',r"riecht (gut|angenehm|nicht unangenehm|frisch)|geruchsneutral|kein(en)? (starke[nr]? )?geruch|geruch (erträglich|angenehm)|profum|buon odore|odore (gradevole|buono|leggero)|non puzza|huele bien|buen olor|olor agradable|no huele"),
 'value':('pos',r"preis[- ]?leistung|günstig|preiswert|lohnt|prezzo|convenien|economic|precio|barato|económic|calidad[- ]precio"),
 'beats_others':('pos',r"apotheke|andere(n|s)? (mittel|produkt)|alles (andere|mögliche)|besser als|farmacia|altri prodotti|dopo (aver )?provato|l.?unico|tanti prodotti|otros productos|otra marca|probar varios|el único|el mejor|mercadona"),
}
T_PREV={
 'no_efficacy':('neg',r"nichts gebracht|gebracht hat es nichts|nicht geholfen|es como agua|no vale para nada|poco eficiente|no me ha servido|cogio piojos|cogió|igual cogió|non è servito|nie zdały|trotzdem|läuse bekommen|läuse gehabt|hilft (überhaupt |leider |gar )?nicht|wirkt (überhaupt |leider |gar )?nicht|beugt (.*)?nicht vor|nutzlos|keine wirkung|ohne (effekt|wirkung)|preso (i )?pidocchi|presi i pidocchi|non funziona|non serve|inutile|cogid[oa] piojos|cogió piojos|tuvo piojos|ha cogido|han cogido piojos|no funciona|no sirve|no previne|no previene|no protege|igualmente|aun así|não previne|stopped working|doesn.?t work"),
 'smell_bad':('neg',r"smells so strong|cheap fruity|olora|stinkt|gestank|penetrant|unerträglich|insektenspray|gewöhnungsbedürftig|riecht (zu |sehr |stark |unangenehm|intensiv)|geruch (ist )?(sehr |etwas )?(unangenehm|intensiv|stark|gewöhnungs)|sehr intensiv|starke[rn]? geruch|puzza|odore (forte|sgradevole|cattivo)|huele (mal|fatal|mucho|muy fuerte|fuerte|raro)|olor (muy |algo |bastante |un tanto )?(fuerte|desagradable|raro|intenso|empalagoso)|no me gusta el olor|cheira mal|não tem bom cheiro|mal olor|huele un poco mal"),
 'greasy':('neg',r"pelo sucio|áspero|aspero|estropajo|laca|jabon|jabón|sucio|fettig|klebe|klebrig|ungepflegt|ölig|\bunt[aoie]|grass|grasient|graso|aceitos|residuo|pegajos|engrasa|opaco"),
 'damaged':('neg',r"gummi|reißen|reissen|auseinander|haltbarkeit|versiegelt|defekt|sin tap[oó]n|tapa de seguridad|tapón|kaputt|ausgelaufen|undicht|pumpe|sprühkopf|beschädigt|zerrissen|gerissen|reißt|leiert|aperto|rotto|perdeva|erogatore|abiert[oa]|rot[oa]\b|derramad|boquilla|pulverizador|precint|rajita|dañad|atasc|defectuos"),
 'price':('neg',r"teuer|schnell leer|\bcar[oa]\b|piccol|pequeñ|poca cantidad|dura poco|poca duración|100 ?ml|cari[ií]simo|precio elevado|tamaño del bote"),
 'irritation':('neg',r"juck|reiz|\brote\b|ausschlag|prurito|irrit|reseca|picor|alergi|secc"),
 'mislabel':('neg',r"kein anti-läuse|nur zum pflegen|nichts gegen läuse ausrichten|nada sobre piojos|engañ|tötet keine|tötet nicht|keine laus .*tot|non uccide|non elimina|no mata|no elimina|mislead|descripción"),
 'works':('pos',r"läusefrei|keine läuse|verschont|fern|wirkt|wirksam|hilft|funktioniert|schützt|abwehr|mai (preso|avuto)|niente pidocchi|funziona|efficace|protegge|ni un piojo|no (ha|han) cogido|nunca (han|ha) cogido|jamás|funciona|eficaz|efectivo|protege|libre de piojos|sin piojos|evita|previene|a raya|alejad|funcion"),
 'smell_good':('pos',r"riecht (gut|schön|angenehm|frisch|toll|sehr frisch)|angenehme[rn]? (duft|geruch)|dezent|duft|profum|buon odore|odore (buono|gradevole|piacevole|delicato)|huele (bien|genial|muy bien|super bien|súper bien|fenomenal|rico|divino|bastante bien|muy rico)|buen olor|olor (agradable|rico|muy bueno|dulce)|fresa|manzana|piruleta|melocot|aroma (rico|agradable|suave)|cheiroso|cheira (muito )?bem|cheiro agradável"),
 'detangle':('pos',r"kämmbar|kämmen|geschmeidig|weich|pflegend|districa|morbid|lucid|pettinare|desenred|desenrred|suave|peinar|sin tirones|acondicion|desembara"),
 'not_greasy':('pos',r"nicht fettig|keine rückstände|ohne rückstände|ohne flecken|non unge|no (deja|queda)( el pelo)? (grasiento|graso|pegajoso)|no engrasa|nada gras|no ensucia|sin dejar el pelo grasiento|no queda pegajoso|no reseca"),
 'easy':('pos',r"einfach|täglich|morgens|facile|ogni mattina|quotidian|fácil|cada (día|mañana)|a diario|todos los días|rutina|diariamente|cómod|práctic"),
 'natural':('pos',r"teebaum|natürlich|ohne chemie|natural|tea tree|oli essenziali|\bbio\b|árbol de té|arbol del te|vegano|cruelty"),
 'value':('pos',r"preis|günstig|prezzo|convenien|precio|barato|económic|bote grande|calidad precio"),
 'peace':('pos',r"beruhig|gefühl|sicheren seite|zur sicherheit|tranquill|tranquilidad|tranquila"),
}
LABELS={
 'not_work':'Did not kill lice — live lice after treatment','nits':'Nits survive — second round needed','greasy':'Greasy / hard to rinse out','comb':'Comb (quality / included or missing)',
 'smell_bad':'Strong / unpleasant smell','irritation':'Irritation — scalp, eyes, breathing','hair_damage':'Dries out / damages hair','damaged':'Damaged, opened, incomplete or expired on arrival',
 'price':'Too expensive / bottle too small','works':'Killed the lice','one_app':'One application was enough','fast':'Fast / short contact time','easy':'Easy to apply','gentle':'Gentle on scalp and hair',
 'smell_ok':'Smell acceptable / pleasant','value':'Good value','beats_others':'Worked where other products failed',
 'no_efficacy':'No efficacy — child still got lice','mislabel':'Does not kill lice (prevention bought as treatment)','smell_good':'Pleasant scent','detangle':'Detangles / leaves hair soft','not_greasy':'Non-greasy, no residue',
 'natural':'Natural / tea-tree formula','peace':'Peace of mind',
}
def tag(text,T):
    t=text.lower()
    return [k for k,(kind,rx) in T.items() if re.search(rx,t)]
