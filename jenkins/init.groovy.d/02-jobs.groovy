// Un job par fichier de /opt/pipelines : nom-du-job.Jenkinsfile
import groovy.xml.XmlUtil
import jenkins.model.Jenkins

def j = Jenkins.get()
new File('/opt/pipelines').listFiles().findAll { it.name.endsWith('.Jenkinsfile') }.sort().each { f ->
    def nom = f.name - '.Jenkinsfile'
    // les paramètres sont déclarés tout de suite : sinon Jenkins ne les découvre qu'après un premier build
    def params = (f.text =~ /string\(name: '(\w+)', defaultValue: '([^']*)'/).collect { "<hudson.model.StringParameterDefinition>" +
        "<name>${it[1]}</name><defaultValue>${it[2]}</defaultValue></hudson.model.StringParameterDefinition>" }.join()
    def proprietes = params ? "<hudson.model.ParametersDefinitionProperty><parameterDefinitions>${params}</parameterDefinitions></hudson.model.ParametersDefinitionProperty>" : ''
    def xml = """<flow-definition><keepDependencies>false</keepDependencies><properties>${proprietes}</properties>
<definition class="org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition"><script>${XmlUtil.escapeXml(f.text)}</script><sandbox>true</sandbox></definition>
<disabled>false</disabled></flow-definition>"""
    if (j.getItem(nom) == null) {
        j.createProjectFromXML(nom, new ByteArrayInputStream(xml.getBytes('UTF-8')))
        println "job créé : ${nom}"
    }
}
