// Trois comptes, trois niveaux de droits. Les mots de passe viennent du fichier .env.
import hudson.model.Hudson
import hudson.model.Item
import hudson.model.Computer
import hudson.security.HudsonPrivateSecurityRealm
import hudson.security.GlobalMatrixAuthorizationStrategy
import jenkins.model.Jenkins
import org.jenkinsci.plugins.matrixauth.PermissionEntry

def j = Jenkins.get()
def env = System.getenv()
def royaume = new HudsonPrivateSecurityRealm(false)
['admin': env['JENKINS_ADMIN_MDP'], 'agent': env['JENKINS_AGENT_MDP'], 'lecteur': env['JENKINS_LECTEUR_MDP']].each { nom, mdp ->
    if (!mdp) { throw new IllegalStateException("mot de passe manquant pour ${nom} : lancez ./preparer.sh") }
    royaume.createAccount(nom, mdp)
}
j.setSecurityRealm(royaume)

def droits = new GlobalMatrixAuthorizationStrategy()
droits.add(Jenkins.ADMINISTER, PermissionEntry.user('admin'))
['agent', 'lecteur'].each { nom ->
    droits.add(Jenkins.READ, PermissionEntry.user(nom))
    droits.add(Item.READ, PermissionEntry.user(nom))
    droits.add(Item.EXTENDED_READ, PermissionEntry.user(nom))          // lire la configuration d'un job, donc son Jenkinsfile
}
Item.EXTENDED_READ.setEnabled(true)
Computer.EXTENDED_READ.setEnabled(true)
droits.add(Item.BUILD, PermissionEntry.user('agent'))                  // la seule différence : l'agent peut lancer un build, le lecteur non
j.setAuthorizationStrategy(droits)
j.setNumExecutors(2)
j.save()
